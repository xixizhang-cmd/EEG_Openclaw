#!/usr/bin/env python3
"""
百度千帆大模型API调用脚本
用于搜索增强和信息查询

支持两种认证方式：
1. 千帆应用 API Key + Secret Key（推荐）
2. 百度智能云 AK/SK
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
import base64
import hashlib
import hmac
import time
import urllib.parse

def get_access_token_qianfan(api_key: str, secret_key: str) -> str:
    """使用千帆API Key获取Access Token"""
    token_url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={api_key}&client_secret={secret_key}"
    
    try:
        req = urllib.request.Request(token_url)
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode())
            if "access_token" in result:
                return result["access_token"]
            else:
                raise RuntimeError(f"Token响应错误: {result}")
    except Exception as e:
        raise RuntimeError(f"获取Access Token失败: {e}")

def sign_request(ak: str, sk: str, method: str, path: str, params: dict, body: bytes = b"") -> str:
    """百度智能云IAM签名"""
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    expiration_period = "1800"
    
    # 构建签名字符串
    canonical_uri = urllib.parse.quote(path, safe="/")
    canonical_query_string = "&".join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in sorted(params.items()))
    
    canonical_headers = f"host:aip.baidubce.com\n"
    signed_headers = "host"
    
    payload_hash = hashlib.sha256(body).hexdigest()
    canonical_request = f"{method}\n{canonical_uri}\n{canonical_query_string}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    
    # 计算签名
    signing_key = hmac.new(sk.encode(), timestamp.encode(), hashlib.sha256).hexdigest()
    string_to_sign = f"BCE-SHA256/{timestamp}/{expiration_period}\n{hashlib.sha256(canonical_request.encode()).hexdigest()}"
    signature = hmac.new(signing_key.encode(), string_to_sign.encode(), hashlib.sha256).hexdigest()
    
    return f"BCE {ak}/{timestamp}/{expiration_period}/{signed_headers}/{signature}"

def search_with_qianfan(
    query: str,
    api_key: str = None,
    secret_key: str = None,
    ak: str = None,
    sk: str = None,
    model: str = "ernie-bot-turbo"
) -> str:
    """
    使用百度千帆大模型进行智能搜索和回答
    """
    access_token = None
    
    # 方式1: 使用千帆API Key + Secret Key
    if api_key and secret_key:
        try:
            access_token = get_access_token_qianfan(api_key, secret_key)
        except Exception as e:
            return f"认证错误: {e}"
    
    # 方式2: 使用百度智能云AK/SK（需要IAM签名）
    elif ak and sk:
        # 暂不支持，提示用户使用千帆API Key
        return "请使用千帆控制台的API Key和Secret Key，而不是百度智能云的AK/SK。\n\n获取方式:\n1. 登录 https://console.bce.baidu.com/qianfan/\n2. 进入「应用接入」创建应用\n3. 获取API Key和Secret Key"
    
    else:
        return "错误: 请提供API Key + Secret Key 或 AK + SK"
    
    # 模型endpoint映射
    model_endpoints = {
        "ernie-bot": "completions",
        "ernie-bot-turbo": "eb-instant",
        "ernie-bot-4": "completions_pro",
        "ernie-speed": "ernie_speed"
    }
    
    endpoint = model_endpoints.get(model, "eb-instant")
    url = f"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{endpoint}?access_token={access_token}"
    
    prompt = f"""请作为一个知识搜索助手，针对以下问题提供全面、准确的回答。
如果涉及专业知识，请提供详细的解释和背景信息。

问题/搜索内容: {query}

请提供详细的回答："""

    data = {
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode())
            
            if "result" in result:
                return result["result"]
            elif "error_msg" in result:
                return f"API错误: {result['error_msg']}"
            else:
                return json.dumps(result, ensure_ascii=False, indent=2)
                
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        return f"HTTP错误 {e.code}: {error_body}"
    except urllib.error.URLError as e:
        return f"网络错误: {e.reason}"
    except Exception as e:
        return f"错误: {e}"

def main():
    parser = argparse.ArgumentParser(description="百度千帆智能搜索")
    parser.add_argument("query", help="搜索查询内容")
    parser.add_argument("--api-key", "-k", help="千帆API Key (或设置QIANFAN_API_KEY)")
    parser.add_argument("--secret-key", "-s", help="千帆Secret Key (或设置QIANFAN_SECRET_KEY)")
    parser.add_argument("--ak", help="百度云Access Key ID")
    parser.add_argument("--sk", help="百度云Secret Access Key")
    parser.add_argument("--model", "-m", default="ernie-bot-turbo",
                        choices=["ernie-bot", "ernie-bot-turbo", "ernie-bot-4", "ernie-speed"],
                        help="模型名称 (默认: ernie-bot-turbo)")
    parser.add_argument("--output", "-o", choices=["text", "json"], default="text", help="输出格式")
    
    args = parser.parse_args()
    
    # 获取认证信息
    api_key = args.api_key or os.environ.get("QIANFAN_API_KEY")
    secret_key = args.secret_key or os.environ.get("QIANFAN_SECRET_KEY")
    ak = args.ak or os.environ.get("BAIDU_AK")
    sk = args.sk or os.environ.get("BAIDU_SK")
    
    if not ((api_key and secret_key) or (ak and sk)):
        print("错误: 请提供认证信息", file=sys.stderr)
        print("\n推荐方式 - 使用千帆API Key:", file=sys.stderr)
        print("  export QIANFAN_API_KEY='your_api_key'", file=sys.stderr)
        print("  export QIANFAN_SECRET_KEY='your_secret_key'", file=sys.stderr)
        print("\n或命令行:", file=sys.stderr)
        print("  --api-key XXX --secret-key YYY", file=sys.stderr)
        sys.exit(1)
    
    result = search_with_qianfan(
        args.query,
        api_key=api_key,
        secret_key=secret_key,
        ak=ak,
        sk=sk,
        model=args.model
    )
    
    if args.output == "json":
        print(json.dumps({"query": args.query, "result": result}, ensure_ascii=False, indent=2))
    else:
        print(result)

if __name__ == "__main__":
    main()
