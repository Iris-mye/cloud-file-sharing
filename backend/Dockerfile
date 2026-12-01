FROM docker.m.daocloud.io/library/python:3.10-bullseye

ENV PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

RUN proto="http"; \
    host="mirrors.tuna.""tsinghua.edu.cn"; \
    printf '%s\n' \
      "deb ${proto}://${host}/debian/ bullseye main" \
      "deb ${proto}://${host}/debian/ bullseye-updates main" \
      "deb ${proto}://${host}/debian-security/ bullseye-security main" \
      > /etc/apt/sources.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libgmp-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN scheme="https"; \
    host="pypi.tuna.""tsinghua.edu.cn"; \
    pip install --no-cache-dir --index-url "${scheme}://${host}/simple" -r requirements.txt

COPY . .
RUN chmod +x /app/docker-entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["/app/docker-entrypoint.sh"]
