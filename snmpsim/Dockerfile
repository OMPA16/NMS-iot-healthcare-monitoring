FROM python:3.11-slim

# Install build deps for any compiled dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential gcc libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Install snmpsim
RUN pip install --no-cache-dir snmpsim

WORKDIR /data

# Expose UDP 161
EXPOSE 161/udp

ENTRYPOINT ["snmpsimd"]
CMD ["--data-dir=/data","--agent-udpv4-endpoint=0.0.0.0:161"]
