FROM python:3.12-slim
COPY src/ /app/src/
COPY scripts/action_entrypoint.sh /app/scripts/action_entrypoint.sh
WORKDIR /app
ENV PYTHONPATH=/app/src
ENTRYPOINT ["bash", "/app/scripts/action_entrypoint.sh"]
