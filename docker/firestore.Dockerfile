FROM eclipse-temurin:25-jre-noble@sha256:e1f573688f5faf6da5726c0edc3a52bfd8b160f512532ba3aa5a37a79d5c9ffb AS java
FROM node:24.14.1-trixie-slim@sha256:9707cd4542f400df5078df04f9652a272429112f15202d22b5b8bdd148df494f
COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:$PATH CI=true
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY docker/firebase.json ./firebase.json
COPY firestore.rules firestore.indexes.json ./
COPY docker/emulator.mjs ./emulator.mjs
# Cache emulator binaries at build time; no cloud project credentials needed.
RUN node node_modules/firebase-tools/lib/bin/firebase.js setup:emulators:firestore \
    && node node_modules/firebase-tools/lib/bin/firebase.js setup:emulators:ui \
    && mkdir -p /data/export /home/node/.cache/firebase \
    && cp -a /root/.cache/firebase/. /home/node/.cache/firebase/ \
    && chown -R node:node /data /app /home/node/.cache
USER node
EXPOSE 8000 4000
CMD ["node", "emulator.mjs"]
