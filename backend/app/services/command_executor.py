import os
from typing import Dict, Any, Optional
from app.core.logging import logger


class CommandExecutor:
    """
    执行解析出的指令
    """
    
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    async def execute_command(self, command: Dict[str, Any], skill_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        执行指令
        """
        command_name = command.get("name")
        attributes = command.get("attributes", {})
        
        # SVG 相关标签，忽略不处理
        svg_tags = {'rect', 'polygon', 'line', 'circle', 'path', 'text', 'marker', 'defs', 'pattern', 'svg', 'link', 'g', 'use', 'style', 'title', 'desc'}
        if command_name in svg_tags:
            return None
        
        if command_name == "read":
            return await self._execute_read_command(attributes, skill_name)
        elif command_name == "write":
            return await self._execute_write_command(attributes, skill_name)
        else:
            logger.warning(f"Unknown command: {command_name}")
            return {"error": f"Unknown command: {command_name}"}
    
    async def _execute_read_command(self, attributes: Dict[str, str], skill_name: Optional[str] = None) -> Dict[str, Any]:
        """
        执行read指令
        """
        file_path = attributes.get("file")
        if not file_path:
            return {"error": "Missing 'file' attribute in read command"}
        
        # 构建完整的文件路径
        if skill_name:
            # 对于skill内的文件，使用skill目录
            full_path = os.path.join(self.base_dir, "skills", skill_name, file_path)
        else:
            # 对于根目录的文件，使用base_dir
            full_path = os.path.join(self.base_dir, file_path)
        
        try:
            if not os.path.exists(full_path):
                return {"error": f"File not found: {file_path}"}
            
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return {"success": True, "content": content, "file": file_path}
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            return {"error": f"Error reading file: {str(e)}"}
    
    async def _execute_write_command(self, attributes: Dict[str, str], skill_name: Optional[str] = None) -> Dict[str, Any]:
        """
        执行write指令
        """
        file_path = attributes.get("file")
        content = attributes.get("content", "")
        
        if not file_path:
            return {"error": "Missing 'file' attribute in write command"}
        
        # 构建完整的文件路径，直接写在项目的本地目录下
        full_path = os.path.join(self.base_dir, file_path)
        
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return {"success": True, "file": file_path}
        except Exception as e:
            logger.error(f"Error writing file {file_path}: {str(e)}")
            return {"error": f"Error writing file: {str(e)}"}


command_executor = CommandExecutor()