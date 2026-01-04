# Dockerfile

FROM python:3.12-slim

WORKDIR /app

COPY . /app

# Set pip mirror for faster downloads in China
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

RUN pip install --no-cache-dir -r requirements.txt

# Install standard Chinese font via apt (replaces wget download)
RUN apt-get update && apt-get install -y fonts-wqy-zenhei && \
    apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

EXPOSE 5000

CMD ["python", "app.py"]