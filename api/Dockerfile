FROM python:3.12-slim

WORKDIR /api

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN mkdir -p /api/uploaded_files

COPY . .

RUN useradd -m apiuser
USER apiuser

CMD ["python", "-m", "server"]