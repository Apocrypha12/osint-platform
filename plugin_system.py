"""Plugin/extension system for extensibility."""
from typing import List, Dict, Callable, Any
import json


class PluginInterface:
    """Base plugin interface."""

    def __init__(self, name: str, version: str, author: str):
        self.name = name
        self.version = version
        self.author = author
        self.enabled = False

    def on_load(self):
        """Called when plugin is loaded."""
        pass

    def on_unload(self):
        """Called when plugin is unloaded."""
        pass

    def get_hooks(self) -> Dict[str, Callable]:
        """Return hook handlers."""
        return {}

    def get_commands(self) -> Dict[str, Callable]:
        """Return CLI commands."""
        return {}


class PluginManager:
    """Manage plugins and extensions."""

    def __init__(self):
        self.plugins = {}
        self.hooks = {}
        self.commands = {}

    def register_plugin(self, plugin: PluginInterface) -> bool:
        """Register a plugin."""
        if plugin.name in self.plugins:
            return False

        self.plugins[plugin.name] = plugin
        plugin.on_load()

        # Register hooks
        hooks = plugin.get_hooks()
        for hook_name, handler in hooks.items():
            if hook_name not in self.hooks:
                self.hooks[hook_name] = []
            self.hooks[hook_name].append((plugin.name, handler))

        # Register commands
        commands = plugin.get_commands()
        for cmd_name, handler in commands.items():
            self.commands[cmd_name] = (plugin.name, handler)

        plugin.enabled = True
        return True

    def unregister_plugin(self, plugin_name: str) -> bool:
        """Unregister a plugin."""
        if plugin_name not in self.plugins:
            return False

        plugin = self.plugins[plugin_name]
        plugin.on_unload()

        # Remove hooks
        for hook_name in list(self.hooks.keys()):
            self.hooks[hook_name] = [
                (name, handler) for name, handler in self.hooks[hook_name]
                if name != plugin_name
            ]
            if not self.hooks[hook_name]:
                del self.hooks[hook_name]

        # Remove commands
        commands_to_remove = [cmd for cmd, (name, _) in self.commands.items() if name == plugin_name]
        for cmd in commands_to_remove:
            del self.commands[cmd]

        del self.plugins[plugin_name]
        return True

    def trigger_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        """Trigger a hook."""
        if hook_name not in self.hooks:
            return []

        results = []
        for plugin_name, handler in self.hooks[hook_name]:
            try:
                result = handler(*args, **kwargs)
                results.append(result)
            except Exception as e:
                print(f"Error in plugin {plugin_name} hook {hook_name}: {e}")

        return results

    def execute_command(self, command_name: str, *args, **kwargs) -> Any:
        """Execute a plugin command."""
        if command_name not in self.commands:
            raise ValueError(f"Unknown command: {command_name}")

        plugin_name, handler = self.commands[command_name]
        return handler(*args, **kwargs)

    def list_plugins(self) -> List[dict]:
        """List all plugins."""
        return [
            {
                "name": plugin.name,
                "version": plugin.version,
                "author": plugin.author,
                "enabled": plugin.enabled
            }
            for plugin in self.plugins.values()
        ]


class HookRegistry:
    """Available hooks in the system."""

    HOOKS = {
        "target:added": "Called when a target is added",
        "target:deleted": "Called when a target is deleted",
        "profile:updated": "Called when profile data is updated",
        "post:collected": "Called when a post is collected",
        "analysis:complete": "Called when analysis completes",
        "data:exported": "Called when data is exported",
        "alert:triggered": "Called when alert is triggered"
    }

    @staticmethod
    def get_available_hooks() -> Dict[str, str]:
        """Get all available hooks."""
        return HookRegistry.HOOKS


class DataSourcePlugin(PluginInterface):
    """Plugin for adding new data sources."""

    def __init__(self, name: str, version: str, author: str):
        super().__init__(name, version, author)
        self.source_name = None

    def get_profile(self, username: str) -> dict:
        """Get profile from source."""
        raise NotImplementedError

    def get_posts(self, username: str) -> list:
        """Get posts from source."""
        raise NotImplementedError


class AnalysisPlugin(PluginInterface):
    """Plugin for adding new analysis capabilities."""

    def __init__(self, name: str, version: str, author: str):
        super().__init__(name, version, author)
        self.analysis_type = None

    def analyze(self, data: dict) -> dict:
        """Run analysis."""
        raise NotImplementedError


class ExportPlugin(PluginInterface):
    """Plugin for adding export formats."""

    def __init__(self, name: str, version: str, author: str):
        super().__init__(name, version, author)
        self.export_format = None

    def export(self, data: dict, output_path: str) -> bool:
        """Export data."""
        raise NotImplementedError
