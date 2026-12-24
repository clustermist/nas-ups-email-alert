FROM python:3.12-alpine
WORKDIR /app
COPY ups_alert.py /app/ups_alert.py
ENV TZ=Asia/Shanghai
CMD ["python3", "/app/ups_alert.py"]
