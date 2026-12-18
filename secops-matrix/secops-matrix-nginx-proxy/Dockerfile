FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY nginx.conf /etc/nginx/nginx.conf
USER root
RUN rm -f /etc/nginx/conf.d/default.conf
USER nginx
COPY conf.d/ /etc/nginx/conf.d/
EXPOSE 8080
