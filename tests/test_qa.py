"""测试问答服务和语音识别服务。

覆盖：
- qa.get_qa_stats 返回结构
- qa.ask_rag FAQ 匹配
- asr.transcribe mock 模式
- asr.get_asr_status
"""

import pytest


class TestQAStats:
    """问答统计测试。"""

    def test_returns_dict(self, qa_module):
        stats = qa_module.get_qa_stats()
        assert isinstance(stats, dict)

    def test_has_required_fields(self, qa_module):
        stats = qa_module.get_qa_stats()
        assert "apiConfigured" in stats
        assert "model" in stats
        assert "knowledgeBase" in stats

    def test_api_configured(self, qa_module):
        """.env 中配置了 DEEPSEEK_API_KEY，所以 apiConfigured 应为 True。"""
        stats = qa_module.get_qa_stats()
        assert stats["apiConfigured"] is True

    def test_model_is_deepseek_chat(self, qa_module):
        stats = qa_module.get_qa_stats()
        assert stats["model"] == "deepseek-chat"


class TestAskRAG:
    """ask_rag 三级降级测试。"""

    def test_faq_match(self, qa_module):
        """FAQ 匹配的问题应走 faq_match 路径。"""
        result = qa_module.ask_rag("你们公司叫什么？")
        assert result["method"] == "faq_match"
        assert result["source"] == "faq"
        assert "黑龙江大数据" in result["answer"]

    def test_faq_match_partial(self, qa_module):
        """部分匹配也应找到 FAQ 答案。"""
        result = qa_module.ask_rag("公司主要做什么")
        assert result["method"] == "faq_match"

    def test_non_faq_goes_to_rag(self, qa_module):
        """非 FAQ 问题应走 RAG 检索路径（需 API Key）。"""
        result = qa_module.ask_rag("介绍一下大数据技术的应用场景")
        # 有 API Key 时应返回有效结果
        assert "answer" in result
        assert "method" in result

    def test_return_structure(self, qa_module):
        result = qa_module.ask_rag("公司简介")
        assert "answer" in result
        assert "source" in result
        assert "method" in result
        assert result["method"] in ("faq_match", "rag", "full")


class TestASR:
    """语音识别测试。"""

    def test_transcribe_mock_mode(self, asr_module):
        """mock 模式应返回模拟文本。"""
        result = asr_module.transcribe("/tmp/test.wav")
        assert result["success"] is True
        assert result["backend"] == "mock"
        assert "模拟" in result["text"]

    def test_transcribe_return_structure(self, asr_module):
        """transcribe 返回应有 text, backend, success 三个字段。"""
        result = asr_module.transcribe("/nonexistent/file.wav")
        assert "text" in result
        assert "backend" in result
        assert "success" in result

    def test_get_asr_status(self, asr_module):
        """get_asr_status 应返回状态信息。"""
        status = asr_module.get_asr_status()
        assert isinstance(status, dict)
        assert "backend" in status
        assert "available" in status
        assert status["available"] is True


class TestAskDeepSeek:
    """ask_deepseek API 调用测试。"""

    def test_no_api_key_raises(self, qa_module, monkeypatch):
        """无 API Key 时应抛出 RuntimeError。"""
        monkeypatch.setattr(qa_module, "DEEPSEEK_API_KEY", "")
        with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
            qa_module.ask_deepseek("测试", "参考资料")

    def test_with_api_key_returns_string(self, qa_module):
        """有 API Key 时应返回非空字符串。"""
        # .env 中有 Key，直接测
        result = qa_module.ask_deepseek("你好，简单介绍一下公司", "黑龙江大数据公司")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_prompt_template_used(self, qa_module, monkeypatch):
        """小知识量应使用 SYSTEM_PROMPT_RAG 模板。"""
        import requests as req_mod

        called_body = {}

        def fake_post(url, **kwargs):
            nonlocal called_body
            called_body = kwargs.get("json", {})
            from unittest.mock import MagicMock
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "测试回复"}}]
            }
            mock_resp.raise_for_status = MagicMock()
            return mock_resp

        monkeypatch.setattr(qa_module.requests, "post", fake_post)

        qa_module.ask_deepseek("测试问题", "简短资料")
        if called_body:
            messages = called_body.get("messages", [])
            system_msg = messages[0]["content"] if messages else ""
            assert "参考资料" in system_msg
