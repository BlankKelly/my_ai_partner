from typing import Optional, Dict, Any, Callable, Type


class ToolBase:
    """工具基类"""
    name: str
    description: str
    parameters: Dict[str, Any]

    async def execute(self, **kwargs) -> str:
        """执行工具"""
        raise NotImplementedError


class ToolRegistry:
    """工具注册表"""
    def __init__(self):
        self._tools: Dict[str, ToolBase] = {}

    def register(self, tool: ToolBase):
        """注册工具"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[ToolBase]:
        """获取工具"""
        return self._tools.get(name)

    def list(self) -> Dict[str, Dict[str, Any]]:
        """列出所有工具"""
        tools_info = {}
        for name, tool in self._tools.items():
            tools_info[name] = {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters
            }
        return tools_info


# 全局工具注册表
tool_registry = ToolRegistry()
