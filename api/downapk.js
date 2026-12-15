import { Readable } from "node:stream";

const DOMAINES_AUTORISES = ["dl.apkvision.org", "dl.apkvision.net", "dl2.apkvision.org", "dl2.apkvision.net"];

export default async function handler(req, res) {
  const { url } = req.query;
  if (!url) return res.status(400).send("Paramètre url manquant");

  let cible;
  try { cible = new URL(url); } catch { return res.status(400).send("URL invalide"); }

  if (!DOMAINES_AUTORISES.includes(cible.hostname)) {
    return res.status(403).send("Domaine non autorisé");
  }

  const upstream = await fetch(cible, { headers: { Referer: "https://apkvision.org/" } });
  if (!upstream.ok || !upstream.body) {
    return res.status(502).send("Téléchargement impossible (" + upstream.status + ")");
  }

  res.setHeader("Content-Type", upstream.headers.get("Content-Type") || "application/octet-stream");
  const taille = upstream.headers.get("Content-Length");
  if (taille) res.setHeader("Content-Length", taille);
  const nomFichier = cible.pathname.split("/").pop() || "fichier.apk";
  res.setHeader("Content-Disposition", `attachment; filename="${nomFichier}"`);

  Readable.fromWeb(upstream.body).pipe(res);
}