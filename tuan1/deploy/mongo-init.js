db.getSiblingDB("auth").createUser({
  user: "auth",
  pwd: process.env.MONGO_PASSWORD,
  roles: [{role: "readWrite", db: "auth"}]
})
