"""AI服务模块 - 兼容 OpenAI API，连接池复用"""
import httpx
import json
from typing import Optional, AsyncGenerator
from app.core.config import config, ProviderConfig, ModelConfig
from app.core.logger import logger


class AIService:
    """AI服务 - 全局 httpx.AsyncClient 连接池复用"""

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        """获取或创建全局 httpx 客户端（连接池复用）"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(300.0, connect=30.0),
                limits=httpx.Limits(
                    max_connections=20,
                    max_keepalive_connections=5,
                    keepalive_expiry=60.0,
                ),
            )
        return self._client

    async def close(self):
        """关闭连接池（应用 shutdown 时调用）"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
            logger.info("🔌 AI Service httpx 连接池已关闭")

    # ==================== 公共方法 ====================

    async def generate(
        self,
        provider_name: str,
        model_id: str,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """生成内容（非流式）"""
        provider_config = self._resolve_provider(provider_name)
        model_config = self._resolve_model(provider_config, model_id)
        temp = temperature if temperature is not None else config.llm.temperature
        tokens = max_tokens if max_tokens is not None else model_config.maxTokens

        logger.info(f"🤖 调用 {provider_name}/{model_id} (temp={temp}, max_tokens={tokens})")

        headers = self._build_headers(provider_config.api_key)
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
        }

        client = self._get_client()
        response = await client.post(
            f"{provider_config.base_url}/chat/completions",
            headers=headers,
            json=payload,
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
          {"type": "thinking", "content": "..."}        - 思考过程
          {"type": "content", "content": "..."}         - 正文内容
          {"type": "done", "content": "", "usage": {...}} - 完成
          {"type": "error", "content": "..."}           - 错误
        """
        try:
            provider_config = self._resolve_provider(provider_name)
            model_config = self._resolve_model(provider_config, model_id)
        except ValueError as e:
            yield {"type": "error", "content": str(e)}
            return

        temp = temperature if temperature is not None else config.llm.temperature
        tokens = max_tokens if max_tokens is not None else model_config.maxTokens

        logger.info(f"🤖 流式调用 {provider_name}/{model_id} (temp={temp}, max_tokens={tokens})")

        headers = self._build_headers(provider_config.api_key)
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
            "stream": True,
        }

        try:
            client = self._get_client()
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

                    data_str = line[6:]
                    if data_str == "[DONE]":
                        yield {"type": "done", "content": ""}
                        return

                    try:
                        data = json.loads(data_str)
                        choices = data.get("choices", [])
                        if not choices:
                            usage = data.get("usage")
                            if usage:
                                yield {"type": "done", "content": "", "usage": usage}
                            continue

                        delta = choices[0].get("delta", {})
                        usage = data.get("usage")

                        reasoning = delta.get("reasoning_content")
                        if reasoning:
                            yield {"type": "thinking", "content": reasoning}

                        content = delta.get("content")
                        if content:
                            yield {"type": "content", "content": content}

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
            {"role": "user", "content": user_prompt},
        ]
        return await self.generate(provider_name, model_id, messages)

    # ==================== 内部工具 ====================

    @staticmethod
    def _build_headers(api_key: str) -> dict:
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _resolve_provider(provider_name: str) -> ProviderConfig:
        provider_config = config.llm.get_provider(provider_name)
        if not provider_config:
            raise ValueError(f"未找到provider: {provider_name}")
        return provider_config

    @staticmethod
    def _resolve_model(provider_config: ProviderConfig, model_id: str) -> ModelConfig:
        model_config = config.llm.get_model_info(provider_config.name, model_id)
        if not model_config:
            raise ValueError(f"未找到模型: {model_id}")
        return model_config


# 全局实例
ai_service = AIService()
