"""AI服务模块"""
import httpx
import json
import asyncio
from typing import Optional, AsyncGenerator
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
        """生成内容（非流式）"""
        provider_config = config.llm.get_provider(provider_name)
        if not provider_config:
            raise ValueError(f"未找到provider: {provider_name}")

        model_config = config.llm.get_model_info(provider_name, model_id)
        if not model_config:
            raise ValueError(f"未找到模型: {model_id}")

        temp = temperature if temperature is not None else config.llm.temperature
        tokens = max_tokens if max_tokens is not None else model_config.maxTokens

        logger.info(f"🤖 调用 {provider_name}/{model_id} (temp={temp}, max_tokens={tokens})")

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

    async def stream(
        self,
        provider_name: str,
        model_id: str,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[dict, None]:
        """流式生成，yield 事件字典
        
        事件类型:
          {"type": "thinking", "content": "..."}   - 思考过程
          {"type": "content", "content": "..."}    - 正文内容
          {"type": "done", "content": "", "usage": {...}} - 完成
          {"type": "error", "content": "..."}      - 错误
        """
        provider_config = config.llm.get_provider(provider_name)
        if not provider_config:
            yield {"type": "error", "content": f"未找到provider: {provider_name}"}
            return

        model_config = config.llm.get_model_info(provider_name, model_id)
        if not model_config:
            yield {"type": "error", "content": f"未找到模型: {model_id}"}
            return

        temp = temperature if temperature is not None else config.llm.temperature
        tokens = max_tokens if max_tokens is not None else model_config.maxTokens

        logger.info(f"🤖 流式调用 {provider_name}/{model_id} (temp={temp}, max_tokens={tokens})")

        headers = {
            "Authorization": f"Bearer {provider_config.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
            "stream": True,
        }

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=30.0)) as client:
                async with client.stream(
                    "POST",
                    f"{provider_config.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                ) as response:
                    if response.status_code != 200:
                        body = await response.aread()
                        error_msg = f"API调用失败: {response.status_code} - {body.decode()}"
                        logger.error(error_msg)
                        yield {"type": "error", "content": error_msg}
                        return

                    async for line in response.aiter_lines():
                        line = line.strip()
                        if not line or not line.startswith("data: "):
                            continue

                        data_str = line[6:]  # 去掉 "data: " 前缀
                        if data_str == "[DONE]":
                            yield {"type": "done", "content": ""}
                            return

                        try:
                            data = json.loads(data_str)
                            choices = data.get("choices", [])
                            if not choices:
                                # 可能是 usage-only chunk，检查 usage
                                usage = data.get("usage")
                                if usage:
                                    yield {"type": "done", "content": "", "usage": usage}
                                continue
                            delta = choices[0].get("delta", {})
                            usage = data.get("usage")

                            # 思考内容（reasoning_content 字段，MiMo/DeepSeek 等模型支持）
                            reasoning = delta.get("reasoning_content")
                            if reasoning:
                                yield {"type": "thinking", "content": reasoning}

                            # 正文内容
                            content = delta.get("content")
                            if content:
                                yield {"type": "content", "content": content}

                            # 最终 usage 信息
                            if usage:
                                yield {"type": "done", "content": "", "usage": usage}

                        except json.JSONDecodeError:
                            continue

        except httpx.ReadTimeout:
            yield {"type": "error", "content": "请求超时，请重试"}
        except Exception as e:
            logger.error(f"❌ 流式生成失败: {e}", exc_info=True)
            yield {"type": "error", "content": str(e)}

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
