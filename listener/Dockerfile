FROM python:3.12-slim
WORKDIR /app
COPY server.py ./server.py
COPY static ./static
ENV HITS_FILE=/data/hits.json LISTENER_HOST=0.0.0.0
VOLUME /data
EXPOSE 8080
USER 65532:65532
CMD ["python", "server.py"]
