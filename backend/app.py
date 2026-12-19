# -*- coding: utf-8 -*-
"""FastAPI 后端：静态托管 + 题库 API + AI 代理/判分 + 语音转写 + 日志。"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

try:
    from backend import bank, prompts
except ImportError:  # 兼容在 backend/ 目录内直接运行
    import bank  # type: ignore
    import prompts  # type: ignore

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
LOGS_DIR_READY = LOG_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")


# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
def setup_logger() -> logging.Logger:
    logger = logging.getLogger("math_idea_trainer")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = RotatingFileHandler(LOG_DIR / "app.log", maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    logger.propagate = False
    return logger


log = setup_logger()


def log_event(event: str, **fields: Any) -> None:
    safe = {}
    for k, v in fields.items():
        if k.lower() in {"api_key", "authorization", "token", "password"}:
            safe[k] = "***"
        elif isinstance(v, str):
            safe[k] = v if len(v) <= 300 else v[:300] + "…"
        else:
            safe[k] = v
    log.info("%s | %s", event, json.dumps(safe, ensure_ascii=False, default=str))


# ---------------------------------------------------------------------------
# 配置与安全工具
# ---------------------------------------------------------------------------
DEFAULT_AI_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_AI_MODEL = "deepseek-v4-1-flash-261214"
DEFAULT_REASONING_EFFORT = "max"
ALLOWED_REASONING_EFFORTS = {"none", "low", "high", "max"}
DEFAULT_AI_TIMEOUT = 180.0
DEFAULT_ALLOWED_HOSTS = {
    "ark.cn-beijing.volces.com",
    "api.deepseek.com",
    "api.openai.com",
    "dashscope.aliyuncs.com",
    "api.siliconflow.cn",
    "open.bigmodel.cn",
    "api.moonshot.cn",
    "api.minimax.chat",
}


def env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def allowed_ai_hosts() -> set[str]:
    raw = os.getenv("ALLOWED_AI_HOSTS", "")
    hosts = {h.strip().lower() for h in raw.split(",") if h.strip()} if raw else set(DEFAULT_ALLOWED_HOSTS)
    if env_bool("ALLOW_LOCAL_AI_FOR_TESTS", False):
        hosts.update({"127.0.0.1", "localhost"})
    return hosts


def normalize_and_validate_base_url(base_url: str, *, for_asr: bool = False) -> str:
    """只允许 https + 白名单主机（测试环境可显式允许 localhost），防 SSRF。"""
    url = (base_url or "").strip().rstrip("/")
    if not url:
        raise HTTPException(status_code=400, detail="AI 服务地址为空")
    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"}:
        raise HTTPException(status_code=400, detail="AI 服务地址必须以 https:// 开头")
    if parsed.username or parsed.password:
        raise HTTPException(status_code=400, detail="AI 服务地址不允许包含用户名或密码")
    host = (parsed.hostname or "").lower()
    if not host:
        raise HTTPException(status_code=400, detail="AI 服务地址无合法主机名")
    hosts = allowed_ai_hosts()
    local_ok = env_bool("ALLOW_LOCAL_AI_FOR_TESTS", False) and host in {"127.0.0.1", "localhost"}
    if parsed.scheme == "http" and not local_ok:
        raise HTTPException(status_code=400, detail="AI 服务地址必须使用 https（防中间人攻击）")
    if host not in hosts:
        raise HTTPException(
            status_code=400,
            detail=f"该 AI 服务域名不在后端白名单中：{host}。请把域名加入 .env 的 ALLOWED_AI_HOSTS 后重启后端。",
        )
    try:
        port = parsed.port
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="AI 服务地址端口不合法") from exc
    if port and not local_ok and port not in (443,):
        raise HTTPException(status_code=400, detail="AI 服务地址只允许默认 443 端口")
    if parsed.query or parsed.fragment:
        raise HTTPException(status_code=400, detail="AI 服务地址不允许携带 query 或 fragment")
    path = parsed.path.rstrip("/")
    if len(path) > 60 or ".." in path or not re.match(r"^(/[A-Za-z0-9._\-]+)*$", path):
        raise HTTPException(status_code=400, detail="AI 服务地址路径不合法")
    return url


def ai_credentials(payload: dict | None = None) -> dict:
    payload = payload or {}
    raw_base = (payload.get("base_url") or os.getenv("AI_BASE_URL") or DEFAULT_AI_BASE_URL).strip()
    base = normalize_and_validate_base_url(raw_base)
    api_key = (payload.get("api_key") or os.getenv("AI_API_KEY") or "").strip()
    model = (payload.get("model") or os.getenv("AI_MODEL") or DEFAULT_AI_MODEL).strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI 服务未配置：请在后端 .env 设置 AI_API_KEY，或在“设置”页填写 API Key。",
        )
    if not re.match(r"^[A-Za-z0-9._\-/:]{1,120}$", model):
        raise HTTPException(status_code=400, detail="模型名不合法")
    raw_effort = payload.get("reasoning_effort")
    if raw_effort is None:
        raw_effort = os.getenv("AI_REASONING_EFFORT", DEFAULT_REASONING_EFFORT)
    effort = str(raw_effort).strip().lower()
    if effort in {"", "default"}:
        effort = ""
    elif effort not in ALLOWED_REASONING_EFFORTS:
        raise HTTPException(status_code=400, detail="推理强度不合法：可选 max / high / low / none，或留空表示不传。")
    timeout = float(os.getenv("AI_TIMEOUT", str(DEFAULT_AI_TIMEOUT)) or DEFAULT_AI_TIMEOUT)
    return {"base_url": base, "api_key": api_key, "model": model, "reasoning_effort": effort, "timeout": timeout}


class RateLimiter:
    def __init__(self) -> None:
        self.hits: dict[str, deque] = defaultdict(deque)

    def check(self, bucket: str, key: str, limit: int, window: int = 60) -> None:
        now = time.monotonic()
        q = self.hits[f"{bucket}:{key}"]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            retry_after = max(1, int(window - (now - q[0])))
            raise HTTPException(
                status_code=429,
                detail=f"请求过于频繁，请 {retry_after} 秒后再试（每分钟最多 {limit} 次）。",
                headers={"Retry-After": str(retry_after)},
            )
        q.append(now)

    def reset(self) -> None:
        self.hits.clear()


limiter = RateLimiter()


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_env(name: str, default: int) -> int:
    try:
        return max(0, int(os.getenv(name, str(default))))
    except ValueError:
        return default


def enforce_rate(bucket: str, request: Request, env_name: str, default: int) -> None:
    limit = rate_env(env_name, default)
    if limit > 0:
        limiter.check(bucket, client_key(request), limit)


# ---------------------------------------------------------------------------
# Pydantic 模型
# ---------------------------------------------------------------------------
class CredentialMixin(BaseModel):
    base_url: str | None = Field(default=None, max_length=300)
    api_key: str | None = Field(default=None, max_length=256)
    model: str | None = Field(default=None, max_length=120)
    reasoning_effort: str | None = Field(default=None, max_length=20)


class ChatMessage(BaseModel):
    role: str = Field(min_length=2, max_length=20)
    content: str = Field(min_length=1, max_length=12000)

    @field_validator("role")
    @classmethod
    def check_role(cls, v: str) -> str:
        if v not in {"system", "user", "assistant"}:
            raise ValueError("role 只能是 system/user/assistant")
        return v


class ChatRequest(CredentialMixin):
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=1, le=65536)


class CorrectRequest(CredentialMixin):
    text: str = Field(min_length=1, max_length=3000)


class JudgeRequest(CredentialMixin):
    question_id: str = Field(min_length=1, max_length=128)
    text: str = Field(max_length=3000)
    elapsed_seconds: float = Field(default=0, ge=0, le=7200)
    time_limit: int | None = Field(default=None, ge=10, le=1800)


class DemoRequest(CredentialMixin):
    question_id: str = Field(min_length=1, max_length=128)
    time_limit: int = Field(default=120, ge=10, le=1800)


class MethodsRequest(CredentialMixin):
    question_id: str = Field(min_length=1, max_length=128)


class RandomRequest(BaseModel):
    type: str | None = None
    knowledge: str | None = None
    year: int | None = None
    region: str | None = None
    origin: str | None = None
    include_ai: bool = True
    prefer_unseen: bool = False
    seen_ids: list[str] = Field(default_factory=list, max_length=1000)


# ---------------------------------------------------------------------------
# AI 上游调用
# ---------------------------------------------------------------------------
class UpstreamError(Exception):
    def __init__(self, message: str, status_code: int = 502, retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retryable = retryable


def chat_endpoint(base_url: str) -> str:
    return base_url.rstrip("/") + "/chat/completions"


async def call_chat_upstream(
    messages: list[dict],
    creds: dict,
    *,
    temperature: float = 0.2,
    max_tokens: int = 1024,
    json_mode: bool = False,
) -> dict:
    url = chat_endpoint(creds["base_url"])
    headers = {"Authorization": f"Bearer {creds['api_key']}", "Content-Type": "application/json"}
    body: dict[str, Any] = {
        "model": creds["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if creds.get("reasoning_effort"):
        body["reasoning_effort"] = creds["reasoning_effort"]
    if json_mode:
        # 不是所有兼容服务都支持 response_format；默认不发送，由提示词约束 + 解析兜底
        pass
    timeout = httpx.Timeout(creds.get("timeout", 30.0), connect=10.0)
    last_err: Exception | None = None
    for attempt in range(2):  # 失败重试 1 次
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code in (401, 403):
                raise UpstreamError("AI 接口鉴权失败：请检查 API Key 是否正确、是否有该模型权限。", 502, False)
            if resp.status_code == 404:
                raise UpstreamError("AI 接口地址或模型不存在（404），请检查 Base URL、模型名与账户权限。", 502, False)
            if resp.status_code == 429:
                raise UpstreamError("AI 服务限流（429），请稍后再试。", 502, True)
            if resp.status_code >= 500:
                raise UpstreamError(f"AI 服务暂时不可用（HTTP {resp.status_code}），请稍后重试。", 502, True)
            if resp.status_code >= 400:
                detail = ""
                try:
                    detail = str(resp.json().get("error", ""))[:200]
                except Exception:
                    detail = resp.text[:200]
                raise UpstreamError(f"AI 接口返回错误（HTTP {resp.status_code}）：{detail}", 502, False)
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                raise UpstreamError("AI 返回内容为空，请重试。", 502, True)
            content = ((choices[0].get("message") or {}).get("content") or "").strip()
            if not content:
                raise UpstreamError("AI 返回内容为空，请重试。", 502, True)
            return {"content": content, "model": data.get("model") or creds["model"], "usage": data.get("usage") or {}}
        except UpstreamError as exc:
            last_err = exc
            if not exc.retryable or attempt == 1:
                raise
            await _async_sleep(0.6)
        except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as exc:
            last_err = exc
            if attempt == 1:
                raise UpstreamError("AI 请求超时或网络异常，请检查网络后重试。", 502, True) from exc
            await _async_sleep(0.6)
        except Exception as exc:  # JSON 解析等
            last_err = exc
            if attempt == 1:
                raise UpstreamError("AI 返回格式异常，请重试。", 502, True) from exc
            await _async_sleep(0.6)
    raise UpstreamError(f"AI 请求失败：{last_err}", 502, True)


async def _async_sleep(seconds: float) -> None:
    import asyncio
    await asyncio.sleep(seconds)


def extract_json_object(text: str) -> dict | None:
    if not text:
        return None
    s = text.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
    s = re.sub(r"\s*```$", "", s)
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    start = s.find("{")
    end = s.rfind("}")
    if start >= 0 and end > start:
        try:
            obj = json.loads(s[start:end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            return None
    return None


async def call_json_with_repair(
    messages: list[dict],
    creds: dict,
    *,
    temperature: float = 0.0,
    max_tokens: int = 1200,
    validator=None,
) -> dict:
    """调用 AI 并严格解析 JSON；失败时追加“只返回合法 JSON”再试一次。"""
    first = await call_chat_upstream(messages, creds, temperature=temperature, max_tokens=max_tokens)
    obj = extract_json_object(first["content"])
    if obj is not None and (validator is None or validator(obj)):
        return {"obj": obj, "raw": first["content"], "repaired": False, "model": first.get("model", creds["model"])}

    repair_messages = list(messages) + [
        {"role": "assistant", "content": first["content"][:2000]},
        {"role": "user", "content": "格式不合格。请只返回合法 JSON，不要代码块，不要任何多余文字。"},
    ]
    second = await call_chat_upstream(repair_messages, creds, temperature=0.0, max_tokens=max_tokens)
    obj = extract_json_object(second["content"])
    if obj is not None and (validator is None or validator(obj)):
        return {"obj": obj, "raw": second["content"], "repaired": True, "model": second.get("model", creds["model"])}
    raise UpstreamError("AI 返回的不是合法 JSON（已重试 1 次），请点击重试。", 502, True)


# ---------------------------------------------------------------------------
# 判分/纠错结果规范化
# ---------------------------------------------------------------------------
LEVELS = ["正确", "基本正确", "部分正确", "方向错误"]


def level_from_score(score: int) -> str:
    if score >= 85:
        return "正确"
    if score >= 60:
        return "基本正确"
    if score >= 30:
        return "部分正确"
    return "方向错误"


def normalize_judge(obj: dict) -> dict:
    try:
        score = int(round(float(obj.get("score", 0))))
    except (TypeError, ValueError):
        score = 0
    score = max(0, min(100, score))
    level = str(obj.get("level") or "").strip()
    if level not in LEVELS:
        level = level_from_score(score)

    def as_list(v) -> list[str]:
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()][:12]
        if isinstance(v, str) and v.strip():
            return [v.strip()]
        return []

    return {
        "score": score,
        "level": level,
        "matched": as_list(obj.get("matched")),
        "missing": as_list(obj.get("missing")),
        "comment": str(obj.get("comment") or "暂无评语").strip()[:600],
        "suggestion": str(obj.get("suggestion") or "").strip()[:600],
        "matched_method": str(obj.get("matched_method") or "").strip()[:100],
    }


def judge_validator(obj: dict) -> bool:
    return "score" in obj and ("comment" in obj or "level" in obj)


def normalize_correction(obj: dict, original: str) -> dict:
    corrected = obj.get("corrected")
    if not isinstance(corrected, str) or not corrected.strip():
        corrected = original
    corrected = corrected.strip()[:3000]
    changes = []
    raw_changes = obj.get("changes")
    if isinstance(raw_changes, list):
        for c in raw_changes[:30]:
            if isinstance(c, dict):
                changes.append({
                    "from": str(c.get("from") or "")[:200],
                    "to": str(c.get("to") or "")[:200],
                    "reason": str(c.get("reason") or "")[:200],
                    "type": "llm",
                })
    if corrected == original:
        changes = []
    return {"corrected": corrected, "changes": changes}


# ---------------------------------------------------------------------------
# 缓存
# ---------------------------------------------------------------------------
JUDGE_CACHE: dict[str, dict] = {}
METHOD_CACHE_FILE = DATA_DIR / "method_cache.json"
METHOD_CACHE: dict[str, list[dict]] | None = None


def judge_cache_key(qid: str, text: str, model: str, effort: str = "") -> str:
    norm = re.sub(r"\s+", "", text or "")
    return hashlib.sha256(f"{qid}|{norm}|{model}|{effort}".encode("utf-8")).hexdigest()


def _load_method_cache() -> dict[str, list[dict]]:
    global METHOD_CACHE
    if METHOD_CACHE is not None:
        return METHOD_CACHE
    if METHOD_CACHE_FILE.exists():
        try:
            data = json.loads(METHOD_CACHE_FILE.read_text(encoding="utf-8"))
            METHOD_CACHE = data if isinstance(data, dict) else {}
        except Exception:
            METHOD_CACHE = {}
    else:
        METHOD_CACHE = {}
    return METHOD_CACHE


def _save_method_cache() -> None:
    if METHOD_CACHE is None:
        return
    tmp = METHOD_CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(METHOD_CACHE, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, METHOD_CACHE_FILE)


# ---------------------------------------------------------------------------
# FastAPI 应用与中间件
# ---------------------------------------------------------------------------
app = FastAPI(title="高中数学压轴题 · 限时思路训练", version="1.0.0", docs_url="/api/docs", redoc_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    elif request.url.path.startswith("/js/") or request.url.path.startswith("/css/"):
        # 静态脚本/样式每次协商缓存（ETag 未变时仍返回 304），避免更新后浏览器长期用旧版本
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    headers = getattr(exc, "headers", None)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "retryable": exc.status_code >= 500 or exc.status_code == 429}, headers=headers)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log_event("unhandled_error", path=str(request.url.path), error=repr(exc))
    return JSONResponse(status_code=500, content={"detail": "服务器内部错误，请稍后重试。", "retryable": True})


# ---------------------------------------------------------------------------
# 基础 API
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def api_health():
    idx = bank.load_index()
    return {
        "status": "ok",
        "version": app.version,
        "bank_total": idx.get("total", 0),
        "ai_configured": bool(os.getenv("AI_API_KEY")),
        "asr_configured": bool(os.getenv("ASR_BASE_URL") and os.getenv("ASR_API_KEY")),
        "default_model": os.getenv("AI_MODEL") or DEFAULT_AI_MODEL,
        "default_reasoning_effort": os.getenv("AI_REASONING_EFFORT") or DEFAULT_REASONING_EFFORT,
    }


@app.get("/api/config")
async def api_config():
    return {
        "default_base_url": os.getenv("AI_BASE_URL") or DEFAULT_AI_BASE_URL,
        "default_model": os.getenv("AI_MODEL") or DEFAULT_AI_MODEL,
        "default_reasoning_effort": os.getenv("AI_REASONING_EFFORT") or DEFAULT_REASONING_EFFORT,
        "env_ai_configured": bool(os.getenv("AI_API_KEY")),
        "allowed_ai_hosts": sorted(allowed_ai_hosts()),
        "asr_configured": bool(os.getenv("ASR_BASE_URL") and os.getenv("ASR_API_KEY")),
        "rate_limits": {
            "chat_per_min": rate_env("RATE_LIMIT_CHAT", 10),
            "judge_per_min": rate_env("RATE_LIMIT_JUDGE", 10),
            "correct_per_min": rate_env("RATE_LIMIT_CORRECT", 20),
            "asr_per_min": rate_env("RATE_LIMIT_ASR", 10),
            "demo_per_min": rate_env("RATE_LIMIT_DEMO", 10),
            "methods_per_min": rate_env("RATE_LIMIT_METHODS", 10),
            "import_per_min": rate_env("RATE_LIMIT_IMPORT", 20),
        },
    }


@app.get("/api/lexicon")
async def api_lexicon():
    path = DATA_DIR / "math_lexicon.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="数学词表 data/math_lexicon.json 不存在")
    return JSONResponse(content=json.loads(path.read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# 题库 API
# ---------------------------------------------------------------------------
@app.get("/api/questions/index")
async def api_questions_index():
    return bank.load_index()


@app.get("/api/questions")
async def api_questions_list(
    type: str | None = Query(default=None),
    knowledge: str | None = Query(default=None),
    year: int | None = Query(default=None),
    region: str | None = Query(default=None),
    origin: str | None = Query(default=None),
    include_ai: bool = Query(default=True),
    q: str | None = Query(default=None, max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
):
    if type and type not in bank.TYPES:
        raise HTTPException(status_code=400, detail="type 参数非法")
    filters = {
        "type": type or None,
        "knowledge": knowledge or None,
        "year": year,
        "region": (region or "").strip() or None,
        "origin": origin or None,
        "include_ai": include_ai,
        "q": (q or "").strip() or None,
    }
    return bank.query_questions(filters, page=page, page_size=page_size)


@app.post("/api/questions/random")
async def api_random_question(req: RandomRequest):
    filters = req.model_dump()
    if filters.get("type") and filters["type"] not in bank.TYPES:
        raise HTTPException(status_code=400, detail="type 参数非法")
    q = bank.random_question(filters)
    if not q:
        idx = bank.load_index()
        raise HTTPException(
            status_code=404,
            detail=f"当前筛选条件下没有题目（题库共 {idx.get('total', 0)} 道）。请放宽条件：清空知识点/地区，或切换题型、年份。",
        )
    return q


@app.get("/api/questions/{qid}")
async def api_question_public(qid: str):
    q = bank.get_question(qid)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在或题库索引尚未更新")
    return bank.public_question(q)


@app.get("/api/questions/{qid}/solution")
async def api_question_solution(qid: str):
    q = bank.get_question(qid)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    return bank.solution_payload(q)


@app.post("/api/questions/import")
async def api_questions_import(
    request: Request,
    file: UploadFile = File(...),
    dry_run: bool = Form(default=False),
    replace_existing: bool = Form(default=False),
):
    enforce_rate("import", request, "RATE_LIMIT_IMPORT", 20)
    filename = file.filename or "upload.json"
    ext = Path(filename).suffix.lower()
    if ext not in {".json", ".csv", ".xlsx"}:
        raise HTTPException(status_code=400, detail="仅支持 .json / .csv / .xlsx 文件")
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件过大（上限 5MB）")
    report = bank.import_bytes(filename, data, dry_run=dry_run, split=True, replace_existing=replace_existing)
    log_event("bank_import", filename=filename, dry_run=dry_run, imported=report.get("imported"), valid=report.get("valid"), invalid=report.get("invalid"))
    if report.get("fatal"):
        raise HTTPException(status_code=400, detail=f"文件解析失败：{report['fatal']}")
    return report


# ---------------------------------------------------------------------------
# 通用 AI 代理 / 判分 / 纠错 / 演示 / 补充方法
# ---------------------------------------------------------------------------
@app.post("/api/chat")
async def api_chat(req: ChatRequest, request: Request):
    enforce_rate("chat", request, "RATE_LIMIT_CHAT", 10)
    creds = ai_credentials(req.model_dump())
    messages = [m.model_dump() for m in req.messages]
    total_len = sum(len(m["content"]) for m in messages)
    if total_len > 30000:
        raise HTTPException(status_code=413, detail="对话内容过长（上限约 3 万字符）")
    log_event("ai_chat", client=client_key(request), model=creds["model"], base_host=urlparse(creds["base_url"]).hostname, chars=total_len)
    try:
        result = await call_chat_upstream(messages, creds, temperature=req.temperature, max_tokens=req.max_tokens)
    except UpstreamError as exc:
        log_event("ai_chat_error", error=exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return result


@app.post("/api/judge")
async def api_judge(req: JudgeRequest, request: Request):
    enforce_rate("judge", request, "RATE_LIMIT_JUDGE", 10)
    question = bank.get_question(req.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    student_text = req.text.strip()
    if len(student_text) < 10:
        raise HTTPException(status_code=422, detail="请说具体一些（至少 10 个字），再提交判分。")
    creds = ai_credentials(req.model_dump())
    ck = judge_cache_key(req.question_id, student_text, creds["model"], creds.get("reasoning_effort", ""))
    if ck in JUDGE_CACHE:
        cached = dict(JUDGE_CACHE[ck])
        cached["cached"] = True
        log_event("ai_judge_cache_hit", qid=req.question_id, score=cached.get("score"))
        return cached

    limit = req.time_limit or question.get("time_limit") or 120
    messages = prompts.build_judge_messages(question, student_text, int(req.elapsed_seconds), int(limit))
    log_event("ai_judge_start", qid=req.question_id, chars=len(student_text), elapsed=req.elapsed_seconds, model=creds["model"])
    t0 = time.monotonic()
    try:
        parsed = await call_json_with_repair(messages, creds, temperature=0.0, max_tokens=16384, validator=judge_validator)
    except UpstreamError as exc:
        log_event("ai_judge_error", qid=req.question_id, error=exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    result = normalize_judge(parsed["obj"])
    result.update({
        "cached": False,
        "repaired": parsed.get("repaired", False),
        "model": creds["model"],
        "elapsed_ms": int((time.monotonic() - t0) * 1000),
    })
    if len(JUDGE_CACHE) >= 1000:
        JUDGE_CACHE.clear()
    JUDGE_CACHE[ck] = dict(result)
    log_event("ai_judge_done", qid=req.question_id, score=result["score"], level=result["level"], elapsed_ms=result["elapsed_ms"])
    return result


@app.post("/api/correct")
async def api_correct(req: CorrectRequest, request: Request):
    enforce_rate("correct", request, "RATE_LIMIT_CORRECT", 20)
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="没有可纠正的文本")
    creds = ai_credentials(req.model_dump())
    messages = prompts.build_correct_messages(text)
    log_event("ai_correct_start", chars=len(text), model=creds["model"])
    try:
        parsed = await call_json_with_repair(messages, creds, temperature=0.0, max_tokens=8192)
    except UpstreamError as exc:
        log_event("ai_correct_error", error=exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    result = normalize_correction(parsed["obj"], text)
    result["model"] = creds["model"]
    log_event("ai_correct_done", changes=len(result["changes"]), changed=result["corrected"] != text)
    return result


@app.post("/api/demo")
async def api_demo(req: DemoRequest, request: Request):
    enforce_rate("demo", request, "RATE_LIMIT_DEMO", 10)
    question = bank.get_question(req.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    creds = ai_credentials(req.model_dump())
    messages = prompts.build_demo_messages(question, req.time_limit)
    log_event("ai_demo_start", qid=req.question_id, model=creds["model"])
    try:
        result = await call_chat_upstream(messages, creds, temperature=0.5, max_tokens=8192)
    except UpstreamError as exc:
        log_event("ai_demo_error", error=exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    log_event("ai_demo_done", qid=req.question_id, chars=len(result["content"]))
    return {"demo": result["content"], "model": result.get("model", creds["model"])}


@app.post("/api/methods")
async def api_methods(req: MethodsRequest, request: Request):
    enforce_rate("methods", request, "RATE_LIMIT_METHODS", 10)
    question = bank.get_question(req.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    existing = list(question.get("methods") or [])
    if len(existing) >= 3 or (question.get("methods_limited") and question.get("origin") == "real_exam"):
        return {"methods": existing, "ai_supplemented": False, "cached": True}
    cache = _load_method_cache()
    cached = cache.get(req.question_id)
    if cached and len(cached) + len(existing) >= 3:
        return {"methods": existing + cached, "ai_supplemented": True, "cached": True}
    creds = ai_credentials(req.model_dump())
    need = max(1, 3 - len(existing))
    messages = prompts.build_methods_messages(question, existing, need)
    log_event("ai_methods_start", qid=req.question_id, need=need, model=creds["model"])
    try:
        parsed = await call_json_with_repair(
            messages, creds, temperature=0.3, max_tokens=16384,
            validator=lambda o: isinstance(o.get("methods"), list),
        )
    except UpstreamError as exc:
        log_event("ai_methods_error", qid=req.question_id, error=exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    raw_methods = parsed["obj"].get("methods") or []
    new_methods = []
    for m in raw_methods:
        if not isinstance(m, dict) or not str(m.get("name") or "").strip():
            continue
        new_methods.append({
            "name": str(m.get("name")).strip()[:60],
            "idea": str(m.get("idea") or "").strip()[:400],
            "steps": [str(x).strip()[:300] for x in (m.get("steps") or []) if str(x).strip()][:8],
            "pitfalls": [str(x).strip()[:300] for x in (m.get("pitfalls") or []) if str(x).strip()][:6],
            "condition": str(m.get("condition") or "").strip()[:300],
            "source": "AI 补充",
            "ai_supplemented": True,
        })
    if not new_methods:
        raise HTTPException(status_code=502, detail="AI 未能补充有效方法，请点击重试。")
    need = max(0, 3 - len(existing))
    new_methods = new_methods[:max(need, 1)]
    cache[req.question_id] = new_methods
    _save_method_cache()
    log_event("ai_methods_done", qid=req.question_id, added=len(new_methods))
    return {"methods": existing + new_methods, "ai_supplemented": True, "cached": False}


# ---------------------------------------------------------------------------
# 后端 ASR（可选，仅转发到 .env 配置的服务，绝不接受前端 URL）
# ---------------------------------------------------------------------------
ALLOWED_AUDIO_EXT = {".webm", ".wav", ".mp3", ".m4a", ".ogg", ".mp4", ".aac", ".flac"}


@app.post("/api/asr")
async def api_asr(
    request: Request,
    audio: UploadFile = File(...),
    language: str = Form(default="zh-CN"),
):
    enforce_rate("asr", request, "RATE_LIMIT_ASR", 10)
    asr_base = (os.getenv("ASR_BASE_URL") or "").strip()
    asr_key = (os.getenv("ASR_API_KEY") or os.getenv("AI_API_KEY") or "").strip()
    asr_model = (os.getenv("ASR_MODEL") or "whisper-1").strip()
    if not asr_base or not asr_key:
        raise HTTPException(
            status_code=503,
            detail="后端 ASR 未配置：请在 .env 设置 ASR_BASE_URL、ASR_API_KEY、ASR_MODEL（如 whisper-1）后重启后端；Chrome/Edge 可直接使用浏览器语音识别。",
        )
    try:
        asr_base = normalize_and_validate_base_url(asr_base, for_asr=True)
    except HTTPException as exc:
        raise HTTPException(status_code=400, detail=f"后端 ASR 配置不合法：{exc.detail}") from exc
    filename = audio.filename or "speech.webm"
    ext = Path(filename).suffix.lower() or ".webm"
    if ext not in ALLOWED_AUDIO_EXT:
        raise HTTPException(status_code=400, detail="音频格式不支持（支持 webm/wav/mp3/m4a/ogg 等）")
    lang = (language or "zh-CN").strip()[:16]
    if not re.match(r"^[A-Za-z0-9\-_]{2,16}$", lang):
        lang = "zh-CN"
    data = await audio.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="录音过长（上限 10MB）")
    if len(data) < 100:
        raise HTTPException(status_code=400, detail="录音内容为空，请重新录制")
    url = asr_base.rstrip("/") + "/audio/transcriptions"
    headers = {"Authorization": f"Bearer {asr_key}"}
    files = {"file": (filename, data, audio.content_type or "application/octet-stream")}
    form = {"model": asr_model, "language": lang.split("-")[0].lower(), "response_format": "json"}
    log_event("asr_start", bytes=len(data), lang=lang, host=urlparse(asr_base).hostname)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=10.0)) as client:
            resp = await client.post(url, headers=headers, data=form, files=files)
        if resp.status_code >= 400:
            msg = resp.text[:200]
            log_event("asr_error", status=resp.status_code, body=msg)
            raise HTTPException(status_code=502, detail=f"语音转写服务返回错误（HTTP {resp.status_code}），请稍后重试或改用 Chrome/Edge 自带识别。")
        payload = resp.json()
        text = str(payload.get("text") or "").strip()
        if not text:
            raise HTTPException(status_code=502, detail="语音转写结果为空，请靠近麦克风重说一遍。")
        log_event("asr_done", chars=len(text))
        return {"text": text}
    except HTTPException:
        raise
    except (httpx.TimeoutException, httpx.NetworkError) as exc:
        log_event("asr_network_error", error=repr(exc))
        raise HTTPException(status_code=502, detail="语音转写请求超时或网络异常，请重试。")
    except Exception as exc:
        log_event("asr_parse_error", error=repr(exc))
        raise HTTPException(status_code=502, detail="语音转写服务返回格式异常，请重试。")


# ---------------------------------------------------------------------------
# 静态前端托管（必须放在所有 API 路由之后）
# ---------------------------------------------------------------------------
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")
    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        ico = FRONTEND_DIR / "assets" / "logo.svg"
        if ico.exists():
            return FileResponse(ico, media_type="image/svg+xml")
        raise HTTPException(status_code=404)

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        # API 未匹配的路径不能落到 index.html，否则返回 HTML 会误导前端
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API 不存在")
        candidate = (FRONTEND_DIR / full_path).resolve()
        if str(candidate).startswith(str(FRONTEND_DIR.resolve())) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIR / "index.html")