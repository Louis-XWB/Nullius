"""CLI entry point for nullius."""

from __future__ import annotations

import click

from .agent import Agent
from .ai.base import AIBackend


def create_backend(backend_name: str) -> AIBackend:
    """Create an AI backend by name."""
    if backend_name == "claude":
        from .ai.claude_backend import ClaudeBackend
        return ClaudeBackend()
    elif backend_name == "openai":
        from .ai.openai_backend import OpenAIBackend
        return OpenAIBackend()
    elif backend_name == "gemini":
        from .ai.gemini_backend import GeminiBackend
        return GeminiBackend()
    else:
        raise click.BadParameter(f"Unknown backend: {backend_name}")


@click.group()
@click.version_option(package_name="nullius")
def main():
    """Nullius - macOS intelligent automation agent."""
    pass


@main.command()
@click.argument("task")
@click.option(
    "--backend", "-b",
    default="claude",
    type=click.Choice(["claude", "openai", "gemini"]),
    help="AI backend to use.",
)
@click.option("--max-steps", "-m", default=20, help="Maximum steps before stopping.")
@click.option("--no-screenshot", is_flag=True, help="Disable screenshot (use only Accessibility API).")
@click.option("--verbose", "-v", is_flag=True, help="Show detailed perception data.")
def run(task: str, backend: str, max_steps: int, no_screenshot: bool, verbose: bool):
    """Run a task described in natural language.

    Example: nullius run "打开计算器并点击数字5"
    """
    ai_backend = create_backend(backend)
    agent = Agent(
        backend=ai_backend,
        max_steps=max_steps,
        use_screenshot=not no_screenshot,
        verbose=verbose,
    )
    agent.run(task)


@main.command()
@click.option("--depth", "-d", default=4, help="Max depth of UI tree to show.")
def inspect(depth: int):
    """Inspect the UI element tree of the frontmost application."""
    from .perception.accessibility import check_accessibility_permission, get_ui_tree

    if not check_accessibility_permission():
        click.echo(
            "❌ Accessibility permission not granted.\n"
            "   Go to System Settings > Privacy & Security > Accessibility\n"
            "   and add your terminal app."
        )
        return

    click.echo("Reading UI tree of frontmost application...\n")
    tree = get_ui_tree(max_depth=depth)
    if tree:
        click.echo(tree.to_text())
    else:
        click.echo("❌ Could not read UI tree. Is an application focused?")


@main.command()
@click.option("--output", "-o", default=None, help="Save screenshot to file.")
def screenshot(output: str | None):
    """Capture a screenshot of the current screen."""
    from .perception.screenshot import capture_to_file, capture_screen

    if output:
        capture_to_file(output)
        click.echo(f"📸 Screenshot saved to {output}")
    else:
        img = capture_screen()
        click.echo(f"📸 Screen size: {img.width}x{img.height}")
        default_path = "/tmp/nullius_screenshot.png"
        capture_to_file(default_path)
        click.echo(f"   Saved to {default_path}")


if __name__ == "__main__":
    main()
