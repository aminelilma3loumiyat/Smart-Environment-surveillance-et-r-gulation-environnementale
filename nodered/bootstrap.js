const fs = require("fs");
const bcrypt = require("bcryptjs");
const user = process.env.NODERED_USER;
const password = process.env.NODERED_PASSWORD;
if (!user || !password) throw new Error("WEB_USER and WEB_PASSWORD must be set in .env");
const mqttUser = process.env.MQTT_USER;
const mqttPassword = process.env.MQTT_PASSWORD;
const dbUser = process.env.MYSQL_USER;
const dbPassword = process.env.MYSQL_PASSWORD;
if (!mqttUser || !mqttPassword || !dbUser || !dbPassword) {
  throw new Error("MQTT et MySQL credentials must be set in .env");
}
const hash = bcrypt.hashSync(password, 8);
const settings = `module.exports = {
  flowFile: "flows.json",
  flowFilePretty: true,
  credentialSecret: false,
  httpNodeAuth: { user: ${JSON.stringify(user)}, pass: ${JSON.stringify(hash)} },
  adminAuth: {
    type: "credentials",
    users: [{ username: ${JSON.stringify(user)}, password: ${JSON.stringify(hash)}, permissions: "*" }]
  }
};
`;
fs.writeFileSync("/data/settings.js", settings, {mode: 0o600});
const flowVersion = "smart-environment-v6";
const versionPath = "/data/.project-flow-version";
let hasProjectFlow = false;
try {
  const savedFlows = JSON.parse(fs.readFileSync("/data/flows.json", "utf8"));
  hasProjectFlow = Array.isArray(savedFlows) && savedFlows.some((flow) => flow.id === "process-measurement");
} catch (_) {
  hasProjectFlow = false;
}
if (
  !fs.existsSync(versionPath) ||
  fs.readFileSync(versionPath, "utf8") !== flowVersion ||
  !hasProjectFlow
) {
  fs.copyFileSync("/opt/nodered-flows.json", "/data/flows.json");
  fs.writeFileSync(versionPath, flowVersion);
  fs.writeFileSync("/data/flows_cred.json", JSON.stringify({
    "broker-config-main": { username: mqttUser, password: mqttPassword },
    "mysql-config": { user: dbUser, password: dbPassword }
  }), {mode: 0o600});
}
