FROM docker.m.daocloud.io/library/node:22-alpine AS build

WORKDIR /app

RUN npm config set registry https://registry.npmmirror.com \
    && npm config set fetch-retries 5

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .

ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

FROM docker.m.daocloud.io/library/nginx:1.27-alpine

ENV TZ=Asia/Shanghai

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
