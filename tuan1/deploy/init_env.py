"""Generate a new, untracked Compose environment. Never overwrite existing secrets."""
from pathlib import Path
from secrets import token_hex
import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("namespace")
parser.add_argument("tag")
parser.add_argument("host")
parser.add_argument("--local", action="store_true")
parser.add_argument("--shared-repo", action="store_true")
args = parser.parse_args()
path = Path(".env.trial" if args.local else ".env.prod")
tls = (Path.home() / ".auth-api-tls").as_posix() if args.local else "/etc/auth-api/tls"
settings = dict(DOCKERHUB_USER=args.namespace, IMAGE_TAG=args.tag,
                BACKEND_REPO="auth-api", FRONTEND_REPO="auth-web",
                PUBLIC_HOST=args.host, TLS_DIR=tls,
                BIND_IP="127.0.0.1" if args.local else "0.0.0.0",
                HTTP_PORT=18080 if args.local else 80,
                HTTPS_PORT=18443 if args.local else 443)
if args.shared_repo:
    settings.update(FRONTEND_REPO='auth-api', FRONTEND_TAG_PREFIX='web-')
for name in ("SECRET_KEY", "MYSQL_ROOT_PASSWORD", "MYSQL_PASSWORD",
             "MONGO_ROOT_PASSWORD", "MONGO_PASSWORD", "REDIS_PASSWORD"):
    settings[name] = token_hex(32)
with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
    for key, value in settings.items():
        f.write(f"{key}={value}\n")
print("Created", path)
