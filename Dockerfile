FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY .streamlit .streamlit
COPY app app

EXPOSE 8501

CMD ["streamlit", "run", "app/main.py", "--server.headless", "true", "--server.port", "8501"]
