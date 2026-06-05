"""AI服务模块"""
import httpx
from typing import Optional
from app.core.config import config
from app.core.logger import logger


class AIService:
    """AI服务 - 兼容OpenAI API"""

    async def generate(
        self,
        provider_name: str,
        model_id: str,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """生成内容"""
        # 获取provider配置
        provider_config = config.llm.get_provider(provider_name)
        if not provider_config:
            raise ValueError(f"未找到provider: {provider_name}")

        # 获取模型配置
        model_config = config.llm.get_model_info(provider_name, model_id)
        if not model_config:
            raise ValueError(f"未找到模型: {model_id}")

        # 使用配置或默认值
        temp = temperature if temperature is not None else config.llm.temperature
        tokens = max_tokens if max_tokens is not None else model_config.maxTokens

        logger.info(f"🤖 调用 {provider_name}/{model_id} (temp={temp}, max_tokens={tokens})")

        # 构建请求
        headers = {
            "Authorization": f"Bearer {provider_config.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
        }

        # 发送请求
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{provider_config.base_url}/chat/completions",
                headers=headers,
                json=payload
            )

            if response.status_code != 200:
                error_msg = f"API调用失败: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)

            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            logger.info(f"✅ 生成完成，长度: {len(content)} 字符")
            return content

    async def generate_chapter(
        self,
        provider_name: str,
        model_id: str,
        context: str,
        blueprint: str,
        style_guide: str,
    ) -> str:
        """生成章节内容"""
        system_prompt = """你是一位专业的小说写作助手。请根据提供的上下文信息创作高质量的小说章节。

要求：
1. 严格遵循世界观设定和角色设定
2. 保持情节连贯性
3. 符合指定的写作风格
4. 使用Markdown格式输出"""

        user_prompt = f"""## 上下文信息
{context}

## 本章蓝图
{blueprint}

## 风格要求
{style_guide}

请创作本章内容："""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        return await self.generate(provider_name, model_id, messages)


# 全局实例
ai_service = AIService()
