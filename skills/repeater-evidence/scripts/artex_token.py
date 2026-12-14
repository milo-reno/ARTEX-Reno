#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 ARTEX 页面登录 JWT（仅限本地单用户部署）。
读 jwt.key（容器内 /app/jwt.key），签发 HS256 token，写入 /app/data/.evidence_token。
7 天有效，过期重跑即可。
"""
import argparse
import base64
import hashlib
import hmac
import json
import time


def b64(d):
    return base64.urlsafe_b64encode(d).rstrip(b"=")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default="/app/jwt.key")
    ap.add_argument("--out", default="/app/data/.evidence_token")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--print", action="store_true", help="同时打印完整 token")
    args = ap.parse_args()

    key = open(args.key, "rb").read().strip()
    now = int(time.time())
    h = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    p = b64(json.dumps({"sub": "ARTEX", "exp": now + args.days * 86400, "iat": now},
                       separators=(",", ":")).encode())
    sig = b64(hmac.new(key, h + b"." + p, hashlib.sha256).digest())
    token = (h + b"." + p + b"." + sig).decode()
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(token)
    print(token if args.print else (token[:24] + "..."))


if __name__ == "__main__":
    main()
