FROM nginxinc/nginx-unprivileged:1.29-alpine
COPY nginx.conf /etc/nginx/nginx.conf
USER root
# apk upgrade: base images lag behind Alpine security fixes (the image scan gate blocks fixable HIGH/CRITICAL).
RUN apk upgrade --no-cache && rm -f /etc/nginx/conf.d/default.conf
USER nginx
COPY conf.d/ /etc/nginx/conf.d/
EXPOSE 8080
