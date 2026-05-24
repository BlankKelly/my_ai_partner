import re
from typing import List, Dict, Any


class CommandParser:
    """
    解析LLM输出中的指令，如 <read file="references/style-guide.md" />
    """

    @staticmethod
    def parse_commands(text: str) -> List[Dict[str, Any]]:
        """
        解析文本中的所有指令
        """
        commands = []

        command_tags = {'read', 'write', 'ask_confirmation'}
        xml_pattern = r'<([a-zA-Z0-9_-]+)\s*([^>]*)\s*\/'

        for match in re.finditer(xml_pattern, text):
            command_name = match.group(1)
            if command_name not in command_tags:
                continue
            attributes_str = match.group(2)
            attributes = CommandParser._parse_attributes(attributes_str)
            commands.append({
                "name": command_name,
                "attributes": attributes
            })

        seen = set()
        unique_commands = []
        for cmd in commands:
            key = (cmd["name"], cmd["attributes"].get("file"))
            if key not in seen:
                seen.add(key)
                unique_commands.append(cmd)

        return unique_commands
    
    @staticmethod
    def _parse_attributes(attributes_str: str) -> Dict[str, str]:
        """
        解析指令的属性
        """
        attributes = {}
        # 匹配属性模式：attribute="value"
        pattern = r'([a-zA-Z0-9_-]+)\s*=\s*"([^"]*)"'
        matches = re.finditer(pattern, attributes_str)
        
        for match in matches:
            key = match.group(1)
            value = match.group(2)
            attributes[key] = value
        
        return attributes
    
    @staticmethod
    def extract_content_before_commands(text: str) -> str:
        """
        提取指令之前的内容
        """
        command_tags = {'read', 'write', 'ask_confirmation'}
        pattern = r'<(' + '|'.join(command_tags) + r')\s*[^>]*\/?>'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return text[:match.start()].strip()
        return text.strip()


command_parser = CommandParser()