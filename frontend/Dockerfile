FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json .
RUN npm ci --no-audit --no-fund
COPY . .
ARG VITE_API_URL=/api
RUN npm run build
FROM nginx:alpine
RUN apk add --no-cache openssl
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
COPY tls.sh /docker-entrypoint.d/10-tls.sh
RUN chmod +x /docker-entrypoint.d/10-tls.sh
