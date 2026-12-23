FROM node:22-alpine AS builder
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# Only set this when the API lives on another origin.
ARG VITE_API_URL=
RUN pnpm build

FROM nginx:alpine
ENV BACKEND_URL=http://backend:8000 \
    MAX_UPLOAD=60m \
    NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1
COPY --from=builder /app/dist /usr/share/nginx/html
# The nginx image fills in ${BACKEND_URL} and ${MAX_UPLOAD} at startup.
COPY nginx.conf /etc/nginx/templates/default.conf.template
EXPOSE 80
