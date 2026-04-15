"""
RepoAgent — internal tool for project repository analysis.

NOT exposed via API. Used internally by AutomationAgent to:
- Scan project directories
- Return file paths and structure
- Detect frameworks and languages
- Provide repo metadata for context-enriched automation generation

Usage:
    repo = RepoAgent()
    metadata = await repo.get_repo_metadata("/path/to/project")
"""

import os
import asyncio
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# ── Framework detection patterns ────────────────────────────
FRAMEWORK_INDICATORS: dict[str, list[str]] = {
    # Python
    "pytest": ["pytest.ini", "conftest.py", "pyproject.toml"],
    "selenium-python": ["selenium", "webdriver"],
    "playwright-python": ["playwright"],
    "robot-framework": ["robot", "*.robot"],
    "behave": ["behave.ini", "features/"],
    # JavaScript / TypeScript
    "cypress": ["cypress.config.js", "cypress.config.ts", "cypress/"],
    "playwright-js": ["playwright.config.ts", "playwright.config.js"],
    "jest": ["jest.config.js", "jest.config.ts"],
    "mocha": [".mocharc.yml", ".mocharc.json"],
    "selenium-js": ["selenium-webdriver"],
    # Java
    "junit": ["junit", "src/test/java/"],
    "testng": ["testng.xml", "testng"],
    "cucumber-java": ["src/test/resources/features/"],
    "selenium-java": ["selenium-java"],
    # General
    "maven": ["pom.xml"],
    "gradle": ["build.gradle", "build.gradle.kts"],
    "npm": ["package.json"],
    "pip": ["requirements.txt", "setup.py", "pyproject.toml"],
}

# ── Language detection by extension ─────────────────────────
LANGUAGE_EXTENSIONS: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".java": "java",
    ".cs": "csharp",
    ".rb": "ruby",
    ".go": "go",
    ".rs": "rust",
    ".kt": "kotlin",
    ".swift": "swift",
}

# ── Directories to skip during scanning ─────────────────────
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv",
    "env", ".tox", ".pytest_cache", "dist", "build",
    ".idea", ".vscode", ".gradle", "target", "bin", "obj",
}


class RepoAgent:
    """
    Internal filesystem tool for repository analysis.
    
    Scans project directories and provides structured metadata
    to inform test automation script generation.
    """

    async def scan_directory(
        self, path: str, max_depth: int = 5
    ) -> list[dict[str, Any]]:
        """
        Scan a directory and return file information.
        
        Args:
            path: Absolute path to the directory.
            max_depth: Maximum recursion depth.
            
        Returns:
            List of file info dicts with path, extension, size, type.
        """
        root = Path(path)
        if not root.exists():
            logger.warning("repo_path_not_found", path=path)
            return []

        files: list[dict[str, Any]] = []

        def _scan(current: Path, depth: int) -> None:
            if depth > max_depth:
                return
            try:
                for entry in sorted(current.iterdir()):
                    if entry.name.startswith(".") and entry.is_dir():
                        continue
                    if entry.is_dir():
                        if entry.name in SKIP_DIRS:
                            continue
                        files.append({
                            "path": str(entry.relative_to(root)),
                            "type": "directory",
                            "extension": None,
                            "size": None,
                        })
                        _scan(entry, depth + 1)
                    else:
                        files.append({
                            "path": str(entry.relative_to(root)),
                            "type": "file",
                            "extension": entry.suffix.lower(),
                            "size": entry.stat().st_size,
                        })
            except PermissionError:
                logger.warning("permission_denied", path=str(current))

        # Run in thread pool to avoid blocking async loop
        await asyncio.to_thread(_scan, root, 0)

        logger.info("repo_scanned", path=path, total_files=len(files))
        return files

    async def detect_framework(self, path: str) -> dict[str, Any]:
        """
        Detect testing and build frameworks in a project.
        
        Returns:
            Dict with detected_frameworks list and primary recommendation.
        """
        root = Path(path)
        if not root.exists():
            return {"detected_frameworks": [], "primary": "unknown"}

        detected = []

        def _check() -> None:
            for framework, indicators in FRAMEWORK_INDICATORS.items():
                for indicator in indicators:
                    if indicator.endswith("/"):
                        # Check for directory
                        if (root / indicator.rstrip("/")).is_dir():
                            detected.append(framework)
                            break
                    elif "*" in indicator:
                        # Glob pattern
                        if list(root.rglob(indicator)):
                            detected.append(framework)
                            break
                    else:
                        # Check file existence or content in package files
                        if (root / indicator).exists():
                            detected.append(framework)
                            break
                        # Check in package.json dependencies
                        pkg_json = root / "package.json"
                        if pkg_json.exists():
                            try:
                                import json
                                with open(pkg_json) as f:
                                    pkg = json.load(f)
                                all_deps = {
                                    **pkg.get("dependencies", {}),
                                    **pkg.get("devDependencies", {}),
                                }
                                if indicator in all_deps:
                                    detected.append(framework)
                                    break
                            except Exception:
                                pass
                        # Check in requirements.txt
                        req_txt = root / "requirements.txt"
                        if req_txt.exists():
                            try:
                                content = req_txt.read_text().lower()
                                if indicator.lower() in content:
                                    detected.append(framework)
                                    break
                            except Exception:
                                pass

        await asyncio.to_thread(_check)

        # Deduplicate
        detected = list(dict.fromkeys(detected))

        primary = detected[0] if detected else "unknown"
        logger.info(
            "framework_detected",
            path=path,
            frameworks=detected,
            primary=primary,
        )

        return {
            "detected_frameworks": detected,
            "primary": primary,
        }

    async def detect_languages(self, path: str) -> dict[str, int]:
        """
        Detect programming languages by file extension frequency.
        
        Returns:
            Dict mapping language name to file count.
        """
        files = await self.scan_directory(path, max_depth=4)
        lang_count: dict[str, int] = {}

        for f in files:
            if f["type"] == "file" and f["extension"]:
                lang = LANGUAGE_EXTENSIONS.get(f["extension"])
                if lang:
                    lang_count[lang] = lang_count.get(lang, 0) + 1

        return dict(sorted(lang_count.items(), key=lambda x: x[1], reverse=True))

    async def get_repo_metadata(self, path: str) -> dict[str, Any]:
        """
        Get comprehensive repository metadata.
        
        Combines directory scan, framework detection, and language detection
        into a single metadata payload for agent context enrichment.
        """
        files = await self.scan_directory(path, max_depth=3)
        framework_info = await self.detect_framework(path)
        languages = await self.detect_languages(path)

        # Count file types
        file_count = sum(1 for f in files if f["type"] == "file")
        dir_count = sum(1 for f in files if f["type"] == "directory")

        # Get top-level structure
        top_level = [
            f["path"] for f in files
            if "/" not in f["path"] and "\\" not in f["path"]
        ]

        metadata = {
            "repo_path": path,
            "total_files": file_count,
            "total_directories": dir_count,
            "top_level_entries": top_level,
            "languages": languages,
            "primary_language": next(iter(languages), "unknown"),
            "detected_framework": framework_info["primary"],
            "all_frameworks": framework_info["detected_frameworks"],
        }

        logger.info("repo_metadata_complete", path=path, metadata_keys=list(metadata.keys()))
        return metadata
