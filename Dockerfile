FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 QC_CONTAINER=1 QC_HOME=/data
WORKDIR /srv
COPY app/requirements.txt app/
RUN pip install --no-cache-dir -r app/requirements.txt && mkdir /data && chown 10001:10001 /data
COPY app/ app/
COPY docs/ docs/
USER 10001:10001
EXPOSE 5197
CMD ["python","app/server7.py"]
