FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
# Mặc định 40 bài để chạy thử nhanh; đặt 0 để lấy tất cả
ENV MAX_ARTICLES=40
ENTRYPOINT ["python"]
CMD ["main.py"]
