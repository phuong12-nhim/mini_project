FROM nginx:alpine
RUN apk add --no-cache openssl
COPY --chmod=755 entrypoint.sh /docker-entrypoint.d/40-local-tls.sh
RUN sed -i 's/\r$//' /docker-entrypoint.d/40-local-tls.sh
