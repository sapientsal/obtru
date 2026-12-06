# Bauordner ist der Ordner web.
FROM node:22-alpine AS bau
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_SERVER_ADRESSE=https://obtru-api.unfovia.com
ENV VITE_SERVER_ADRESSE=$VITE_SERVER_ADRESSE
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=bau /app/dist /usr/share/nginx/html
EXPOSE 80
