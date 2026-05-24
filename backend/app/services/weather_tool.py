import asyncio
import httpx
from typing import Optional
from app.core.config import settings
from app.core.logging import logger


async def get_weather(city: Optional[str] = None, date: Optional[str] = None) -> str:
    """
    获取指定城市的天气信息
    
    Args:
        city: 城市名称
        date: 日期，格式为 YYYY-MM-DD，默认为今天
    
    Returns:
        天气信息字符串
    """
    try:
        if not city:
            return "请提供城市名称"
            
        # 从环境变量获取天气 API 密钥
        weather_api_key = getattr(settings, 'WEATHER_API_KEY', None)
        
        if not weather_api_key:
            # 使用模拟数据
            return f"{city} 的天气信息（模拟数据）：\n天气状况：晴朗 (晴朗)\n当前温度：25°C\n体感温度：26°C\n湿度：45%\n风速：3.2 m/s"
        
        # OpenWeatherMap API 端点
        url = f"http://api.openweathermap.org/data/2.5/weather"
        params = {
            'q': city,
            'appid': weather_api_key,
            'units': 'metric',  # 使用摄氏度
            'lang': 'zh_cn'  # 使用中文
        }
        
        # 发送异步请求
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                
                # 解析天气数据
                weather_main = data.get('weather', [{}])[0].get('main', '未知')
                weather_desc = data.get('weather', [{}])[0].get('description', '未知')
                temp = data.get('main', {}).get('temp', 0)
                feels_like = data.get('main', {}).get('feels_like', 0)
                humidity = data.get('main', {}).get('humidity', 0)
                wind_speed = data.get('wind', {}).get('speed', 0)
                
                # 格式化天气信息
                weather_info = f"{city} 的天气信息：\n"
                weather_info += f"天气状况：{weather_main} ({weather_desc})\n"
                weather_info += f"当前温度：{temp}°C\n"
                weather_info += f"体感温度：{feels_like}°C\n"
                weather_info += f"湿度：{humidity}%\n"
                weather_info += f"风速：{wind_speed} m/s"
                
                return weather_info
            else:
                logger.error(f"Weather API error: {response.status_code}")
                return f"{city} 的天气信息：获取失败，请检查城市名称是否正确"
                    
    except Exception as e:
        logger.error(f"Error in get_weather: {str(e)}")
        return f"{city} 的天气信息：获取失败 - {str(e)}"
