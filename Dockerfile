# ┌─────────────────────────────────────┐
# │  G1 导览机器人 — Docker 菜谱        │
# │  把项目打包成标准容器，随处可运行    │
# └─────────────────────────────────────┘

# 第一步：用官方 Python 3.8 作为基础
FROM python:3.8-slim

# 第二步：换成阿里云源（国内加速），装 mpg123 播音频
RUN . /etc/os-release && echo "deb http://mirrors.aliyun.com/debian/ $VERSION_CODENAME main" > /etc/apt/sources.list \
    && echo "deb http://mirrors.aliyun.com/debian-security/ $VERSION_CODENAME-security main" >> /etc/apt/sources.list \
    && apt-get update && apt-get install -y --no-install-recommends \
    mpg123 \
    && rm -rf /var/lib/apt/lists/*

# 第三步：设定工作目录
WORKDIR /app

# 第四步：先装依赖（这一步经常不变，Docker 会缓存加速）
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

# 第五步：把项目文件复制进去
COPY . .

# 第六步：告诉 Docker 这个容器用 8000 端口
EXPOSE 8000

# 第七步：启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
