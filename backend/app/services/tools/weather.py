from app.services.tools.base import ToolBase
from typing import Optional, Dict, Any


class WeatherTool(ToolBase):
    name = "get_weather"
    description = "获取指定城市的天气信息，必须提供城市名称"
    parameters = {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "城市名称，例如：北京、上海、广州等"
            },
            "date": {
                "type": "string",
                "description": "日期，格式为 YYYY-MM-DD，默认为今天"
            }
        },
        "required": ["city"]
    }

    async def execute(self, city: str, date: Optional[str] = None) -> str:
        """执行天气查询"""
        # 这里是模拟实现，实际项目中应该调用真实的天气 API
        if date:
            return f"{city} {date} 的天气信息：晴朗，25°C"
        else:
            return f"{city} 的天气信息：晴朗，25°C"


# 注册天气工具
from app.services.tools.base import tool_registry
tool_registry.register(WeatherTool())
