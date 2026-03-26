# 科室净贡献度排行系统 - 多阶段构建
# 阶段1: Python 构建
FROM python:3.10-slim as python-builder

WORKDIR /app

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 阶段2: Node.js 构建
FROM node:20-slim as node-builder

WORKDIR /app

# 安装 Node.js 依赖
COPY package*.json ./
RUN npm ci --only=production

# 阶段3: 最终镜像
FROM python:3.10-slim

WORKDIR /app

# 安装运行时需要的系统包
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 从 Python 构建阶段复制 Python 环境和依赖
COPY --from=python-builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=python-builder /usr/local/bin /usr/local/bin

# 从 Node.js 构建阶段复制 Node.js 和依赖
COPY --from=node-builder /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=node-builder /usr/local/bin /usr/local/bin

# 复制项目文件
COPY src/ ./src/
COPY bin/ ./bin/
COPY data/ ./data/
COPY templates/ ./templates/
COPY package*.json ./

# 设置工作目录
WORKDIR /app

# 暴露端口（用于 API 服务）
EXPOSE 8000

# 环境变量
ENV PYTHONUNBUFFERED=1
ENV NODE_ENV=production

# 入口点
ENTRYPOINT ["python", "-m", "src.main"]
CMD ["--help"]