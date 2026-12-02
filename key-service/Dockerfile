FROM docker.m.daocloud.io/library/python:3.10-bullseye

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    PIP_NO_CACHE_DIR=1

RUN sed -i 's|deb.debian.org|archive.debian.org|g; /bullseye-updates/d' /etc/apt/sources.list \
    && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99no-check-valid \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates tzdata git build-essential flex bison m4 wget libgmp-dev libssl-dev \
    && ln -snf /usr/share/zoneinfo/${TZ} /etc/localtime \
    && echo ${TZ} > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

RUN cd /tmp \
    && (wget -q https://crypto.stanford.edu/pbc/files/pbc-0.5.14.tar.gz -O pbc.tar.gz \
        || wget -q https://raw.githubusercontent.com/JHUISI/charm/dev/deps/pbc-0.5.14.tar.gz -O pbc.tar.gz) \
    && tar xf pbc.tar.gz \
    && cd pbc-0.5.14 \
    && ./configure --prefix=/usr/local \
    && make -j"$(nproc)" \
    && make install \
    && ldconfig \
    && rm -rf /tmp/pbc*

RUN git clone --depth 1 https://github.com/JHUISI/charm.git /tmp/charm \
    && cd /tmp/charm \
    && git fetch --depth 1 origin b2db00be7adf681c6bc35d35be3682ba047b3577 \
    && git checkout b2db00be7adf681c6bc35d35be3682ba047b3577 \
    && ./configure.sh \
    && python -m pip install . \
    && rm -rf /tmp/charm

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY app ./app

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
