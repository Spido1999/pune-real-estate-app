import express from "express";

const router = express.Router();

router.get("/", (_req, res) => {
  res.json({
    status: "ok",
    message: "Pune Real Estate API",
    version: "1.0.0",
    timestamp: new Date().toISOString(),
  });
});

export default router;
