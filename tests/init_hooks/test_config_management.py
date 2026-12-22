"""Tests for pre-commit config management in the init-hooks pre-commit hook."""

from pathlib import Path

import pytest
import yaml

from andrewaylett_pre_commit_hooks.init_hooks import (
    ARBITRE_HOOK,
    DEFAULT_HOOKS,
    GITHUB_ACTIONS_HOOKS,
    OLD_ACTIONS_LINTER_REPOS,
    RENOVATE_HOOKS,
    ensure_pre_commit_config,
)

# Mark all tests in this module to change directory
pytestmark = pytest.mark.change_dir


@pytest.fixture
def empty_pre_commit_config():
    """Return an empty pre-commit config."""
    return {}


@pytest.fixture
def partial_pre_commit_config():
    """Return a pre-commit config with some hooks but not all."""
    return {
        "repos": [
            {
                "repo": "https://github.com/pre-commit/pre-commit-hooks",
                "rev": "v4.0.0",
                "hooks": [
                    {"id": "trailing-whitespace"},
                    {"id": "end-of-file-fixer"},
                ],
            }
        ]
    }


@pytest.fixture
def pre_commit_config_file(temp_dir, partial_pre_commit_config):
    """Create a pre-commit config file in the temporary directory."""
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"
    with open(file_path, "w") as f:
        yaml.dump(partial_pre_commit_config, f)
    return file_path


@pytest.fixture
def pre_commit_config_with_comments(temp_dir):
    """Create a pre-commit config file with comments in the temporary directory."""
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"
    content = """# See https://pre-commit.com for more information
# See https://pre-commit.com/hooks.html for more hooks
repos:
- repo: https://github.com/pre-commit/pre-commit-hooks
  # Use the latest version
  rev: v4.0.0
  hooks:
  - id: trailing-whitespace
    # Remove trailing whitespace
  - id: end-of-file-fixer
    # Fix end of files
"""
    with open(file_path, "w") as f:
        f.write(content)
    return file_path


def test_ensure_pre_commit_config_empty(temp_dir, empty_pre_commit_config):
    """Test that ensure_pre_commit_config correctly initializes an empty config."""
    # Define a test file path
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Write an empty config to the file
    with open(file_path, "w") as f:
        yaml.dump(empty_pre_commit_config, f)

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that the operation was successful
    assert new_file is False

    # Read the updated config
    with open(file_path) as f:
        config = yaml.safe_load(f)

    # Check that the config has been initialized with the required hooks
    assert "repos" in config
    assert len(config["repos"]) > 0

    # Check that all required repositories are present
    repo_urls = [repo["repo"] for repo in config["repos"]]
    for repo_url in DEFAULT_HOOKS:
        assert repo_url in repo_urls

    # Check that all required hooks are present
    for repo_url, hooks in DEFAULT_HOOKS.items():
        repo = next(repo for repo in config["repos"] if repo["repo"] == repo_url)
        hook_ids = [hook["id"] for hook in repo["hooks"]]
        for hook_id in hooks:
            assert hook_id in hook_ids


def test_ensure_pre_commit_config_partial(
    temp_dir, pre_commit_config_file, partial_pre_commit_config
):
    """Test that ensure_pre_commit_config correctly updates a partial config."""
    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(pre_commit_config_file))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated config
    with open(pre_commit_config_file) as f:
        config = yaml.safe_load(f)

    # Check that the config has been updated with the required hooks
    assert "repos" in config
    assert len(config["repos"]) > 0

    # Check that all required repositories are present
    repo_urls = [repo["repo"] for repo in config["repos"]]
    for repo_url in DEFAULT_HOOKS:
        assert repo_url in repo_urls

    # Check that all required hooks are present
    for repo_url, hooks in DEFAULT_HOOKS.items():
        repo = next(repo for repo in config["repos"] if repo["repo"] == repo_url)
        hook_ids = [hook["id"] for hook in repo["hooks"]]
        for hook_id in hooks:
            assert hook_id in hook_ids

    # Check that existing hooks are preserved
    pre_commit_hooks_repo = next(
        repo
        for repo in config["repos"]
        if repo["repo"] == "https://github.com/pre-commit/pre-commit-hooks"
    )
    hook_ids = [hook["id"] for hook in pre_commit_hooks_repo["hooks"]]
    assert "trailing-whitespace" in hook_ids
    assert "end-of-file-fixer" in hook_ids


def test_preserve_comments(temp_dir, pre_commit_config_with_comments):
    """Test that comments in pre-commit config files are preserved."""
    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(pre_commit_config_with_comments))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated file content
    with open(pre_commit_config_with_comments) as f:
        updated_content = f.read()

    # Check that the comments are preserved
    assert "# See https://pre-commit.com for more information" in updated_content
    assert "# See https://pre-commit.com/hooks.html for more hooks" in updated_content
    assert "# Use the latest version" in updated_content
    assert "# Remove trailing whitespace" in updated_content
    assert "# Fix end of files" in updated_content


def test_no_write_when_no_changes(temp_dir, monkeypatch):
    """Test that ensure_pre_commit_config doesn't write when no changes are needed."""
    # Create a complete pre-commit config with all required hooks
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Create a config with all the default hooks
    config = {"repos": []}
    for repo_url, hooks in DEFAULT_HOOKS.items():
        hook_configs = []
        for hook in hooks:
            if isinstance(hook, str):
                hook_configs.append({"id": hook})
            else:
                hook_configs.append(hook.copy())

        config["repos"].append(
            {
                "repo": repo_url,
                "rev": "main",
                "hooks": hook_configs,
            }
        )

    # Write the config to the file
    with open(file_path, "w") as f:
        yaml.dump(config, f)

    # Create a mock write_yaml_file function to check if it's called
    from unittest.mock import MagicMock

    mock_write = MagicMock(return_value=True)
    monkeypatch.setattr(
        "andrewaylett_pre_commit_hooks.init_hooks.write_yaml_file", mock_write
    )

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that no new file was reported
    assert new_file is False

    # Check that write_yaml_file was not called
    mock_write.assert_not_called()


def test_github_actions_hooks_with_workflows_dir(temp_dir, empty_pre_commit_config):
    """Test that GitHub Actions hooks are added when .github/workflows directory exists."""
    # Create .github/workflows directory
    workflows_dir = Path(temp_dir) / ".github" / "workflows"
    workflows_dir.mkdir(parents=True)

    # Define a test file path
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Write an empty config to the file
    with open(file_path, "w") as f:
        yaml.dump(empty_pre_commit_config, f)

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated config
    with open(file_path) as f:
        config = yaml.safe_load(f)

    # Check that all GitHub Actions hooks are present
    for repo_url, hooks in GITHUB_ACTIONS_HOOKS.items():
        repo = next(
            (repo for repo in config["repos"] if repo["repo"] == repo_url), None
        )
        assert repo is not None, f"Repository {repo_url} not found"
        hook_ids = [hook["id"] for hook in repo["hooks"]]
        for hook in hooks:
            hook_id = hook if isinstance(hook, str) else hook["id"]

            assert hook_id in hook_ids, (
                f"Hook {hook_id} not found in repository {repo_url}"
            )


def test_github_actions_hooks_without_workflows_dir(temp_dir, empty_pre_commit_config):
    """Test that GitHub Actions hooks are not added when .github/workflows directory doesn't exist."""
    # Define a test file path
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Write an empty config to the file
    with open(file_path, "w") as f:
        yaml.dump(empty_pre_commit_config, f)

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated config
    with open(file_path) as f:
        config = yaml.safe_load(f)

    # Check that GitHub Actions hooks are not present
    for repo_url, hooks in GITHUB_ACTIONS_HOOKS.items():
        repo = next(
            (repo for repo in config["repos"] if repo["repo"] == repo_url), None
        )
        if repo is not None:
            hook_ids = [hook["id"] for hook in repo["hooks"]]
            for hook_id in hooks:
                assert hook_id not in hook_ids, (
                    f"Hook {hook_id} found in repository {repo_url}"
                )


def test_renovate_hooks_with_renovate_json(temp_dir, empty_pre_commit_config):
    """Test that Renovate hooks are added when renovate.json file exists."""
    # Create renovate.json file
    renovate_file = Path(temp_dir) / "renovate.json"
    with open(renovate_file, "w") as f:
        f.write("{}")

    # Define a test file path
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Write an empty config to the file
    with open(file_path, "w") as f:
        yaml.dump(empty_pre_commit_config, f)

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated config
    with open(file_path) as f:
        config = yaml.safe_load(f)

    # Check that all Renovate hooks are present
    for repo_url, hooks in RENOVATE_HOOKS.items():
        repo = next(
            (repo for repo in config["repos"] if repo["repo"] == repo_url), None
        )
        assert repo is not None, f"Repository {repo_url} not found"
        hook_ids = [hook["id"] for hook in repo["hooks"]]
        for hook in hooks:
            if isinstance(hook, str):
                hook_id = hook
                assert hook_id in hook_ids, (
                    f"Hook {hook_id} not found in repository {repo_url}"
                )
            else:
                hook_id = hook["id"]
                assert hook_id in hook_ids, (
                    f"Hook {hook_id} not found in repository {repo_url}"
                )
                # Check that the hook has the correct arguments
                hook_config = next(
                    (h for h in repo["hooks"] if h["id"] == hook_id), None
                )
                assert hook_config is not None, (
                    f"Hook {hook_id} not found in repository {repo_url}"
                )
                if "args" in hook:
                    assert "args" in hook_config, (
                        f"Hook {hook_id} does not have args in repository {repo_url}"
                    )
                    assert hook_config["args"] == hook["args"], (
                        f"Hook {hook_id} has incorrect args in repository {repo_url}"
                    )


def test_renovate_hooks_without_renovate_json(temp_dir, empty_pre_commit_config):
    """Test that Renovate hooks are not added when renovate.json file doesn't exist."""
    # Define a test file path
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"

    # Write an empty config to the file
    with open(file_path, "w") as f:
        yaml.dump(empty_pre_commit_config, f)

    # Ensure the pre-commit config
    new_file = ensure_pre_commit_config(str(file_path))

    # Check that the operation was successful but no file was created
    assert new_file is False

    # Read the updated config
    with open(file_path) as f:
        config = yaml.safe_load(f)

    # Check that Renovate hooks are not present
    for repo_url, hooks in RENOVATE_HOOKS.items():
        repo = next(
            (repo for repo in config["repos"] if repo["repo"] == repo_url), None
        )
        if repo is not None:
            hook_ids = [hook["id"] for hook in repo["hooks"]]
            for hook in hooks:
                hook_id = hook if isinstance(hook, str) else hook["id"]
                assert hook_id not in hook_ids, (
                    f"Hook {hook_id} found in repository {repo_url}"
                )


@pytest.mark.parametrize("old_repo", OLD_ACTIONS_LINTER_REPOS)
def test_old_actions_linter_migrated_to_arbitre(temp_dir, old_repo):
    """An older linter is replaced by the local arbitre hook, keeping options."""
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"
    file_path.write_text(
        f"repos:\n- repo: {old_repo}\n  rev: v1.7.0\n  hooks:\n"
        "  - id: jactionlint\n    exclude: ^vendored/\n"
    )
    Path(".github/workflows").mkdir(parents=True)

    ensure_pre_commit_config(str(file_path))

    repos = yaml.safe_load(file_path.read_text())["repos"]
    assert not [r for r in repos if r["repo"] == old_repo]
    (local,) = [r for r in repos if r["repo"] == "local"]
    assert "rev" not in local
    assert local["hooks"] == [{**ARBITRE_HOOK, "exclude": "^vendored/"}]


def test_arbitre_added_once(temp_dir):
    """arbitre is added if absent, and not again, among several local repos."""
    file_path = Path(temp_dir) / ".pre-commit-config.yaml"
    file_path.write_text(
        "repos:\n"
        "- repo: local\n  hooks:\n  - id: one\n"
        "- repo: local\n  hooks:\n  - id: two\n"
    )
    Path(".github/workflows").mkdir(parents=True)

    ensure_pre_commit_config(str(file_path))
    first = file_path.read_text()
    ensure_pre_commit_config(str(file_path))

    assert file_path.read_text() == first
    repos = yaml.safe_load(first)["repos"]
    ids = [h["id"] for r in repos if r["repo"] == "local" for h in r["hooks"]]
    assert ids == ["one", "arbitre", "two"]
