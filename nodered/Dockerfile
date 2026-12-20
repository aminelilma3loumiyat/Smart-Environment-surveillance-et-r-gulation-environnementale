FROM nodered/node-red:latest
USER root
RUN npm install --unsafe-perm --no-update-notifier --no-fund node-red-dashboard node-red-node-mysql
USER node-red
COPY bootstrap.js /usr/src/node-red/bootstrap.js
COPY flows.json /opt/nodered-flows.json
CMD ["sh", "-c", "node /usr/src/node-red/bootstrap.js && node-red --userDir /data"]
