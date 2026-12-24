# The small models beside Patram: the finder of tables and lines, and the two search models. No weights inside; mount them at /weights.
#   docker build -t milaan-helpers helpers
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.16.0 torchvision==0.29.2 rfdetr==1.14.0 sentence-transformers==6.3.0 transformers==5.27.1 fastapi==0.168.4 uvicorn==0.58.0 pillow==13.0.0
COPY server.py /app/server.py
ENV HF_HUB_OFFLINE=1 HOME=/tmp
EXPOSE 8100
HEALTHCHECK --interval=15s --timeout=4s --start-period=180s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8100/health', timeout=3)"]
ENTRYPOINT ["python", "/app/server.py"]
CMD ["--finder", "/weights/finder.pth", "--search", "/weights/search", "--port", "8100"]
