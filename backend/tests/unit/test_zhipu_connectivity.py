"""Test Zhipu AI API connectivity."""

import pytest
import asyncio
from openai import AsyncOpenAI
from app.config import settings


@pytest.mark.asyncio
async def test_zhipu_connection():
    """Test Zhipu AI API connectivity with a simple chat completion."""
    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base
    )

    print(f"\n=== 智谱 AI 连通性测试 ===")
    print(f"API Base URL: {settings.openai_api_base}")
    print(f"Model: {settings.openai_model}")

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": "你是一个简洁的AI助手。"},
                {"role": "user", "content": "用一句话介绍你自己。"}
            ],
            max_tokens=100,
            timeout=30.0
        )

        result = response.choices[0].message.content
        print(f"\n✅ API 连接成功！")
        print(f"📝 模型回复: {result}")
        print(f"📊 Usage: {response.usage}")

        assert result is not None
        assert len(result) > 0

    except Exception as e:
        print(f"\n❌ API 连接失败！")
        print(f"错误信息: {str(e)}")
        raise


@pytest.mark.asyncio
async def test_zhipu_nl2sql_generation():
    """Test Zhipu AI for natural language to SQL conversion."""
    from app.services.nl2sql import nl2sql_service

    print(f"\n=== 智谱 AI NL2SQL 转换测试 ===")

    # 模拟一个简单的数据库元数据
    mock_metadata = {
        "tables": [
            {
                "schemaName": "public",
                "name": "books",
                "rowCount": 30,
                "columns": [
                    {"name": "id", "dataType": "integer", "primaryKey": True, "nullable": False},
                    {"name": "title", "dataType": "varchar", "nullable": False},
                    {"name": "author", "dataType": "varchar", "nullable": False},
                    {"name": "category", "dataType": "varchar", "nullable": True},
                    {"name": "price", "dataType": "numeric", "nullable": True},
                    {"name": "stock", "dataType": "integer", "nullable": True},
                ]
            }
        ],
        "views": []
    }

    test_prompt = "找出所有技术类的书籍，按价格降序排列，只显示前5本"

    try:
        result = await nl2sql_service.generate_sql(
            user_prompt=test_prompt,
            metadata=mock_metadata,
            db_type="postgresql"
        )

        print(f"\n✅ NL2SQL 转换成功！")
        print(f"📝 自然语言: {test_prompt}")
        print(f"🔧 生成的 SQL: {result['sql']}")
        print(f"💡 说明: {result['explanation']}")

        assert result["sql"] is not None
        assert "SELECT" in result["sql"].upper()
        assert "books" in result["sql"].lower()

    except Exception as e:
        print(f"\n❌ NL2SQL 转换失败！")
        print(f"错误信息: {str(e)}")
        raise


if __name__ == "__main__":
    # 直接运行此文件进行测试
    asyncio.run(test_zhipu_connection())
    print("\n" + "="*50)
    asyncio.run(test_zhipu_nl2sql_generation())
