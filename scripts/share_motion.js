const canvas = document.querySelector("canvas"),
  ctx = canvas.getContext("2d", { alpha: false }),
  W = 1200,
  H = 675;
const clip = (n) => Math.max(0, Math.min(1, n)),
  ease = (n) => n * n * (3 - 2 * n),
  tau = 2 * Math.PI;
const images = {};
let city, travel, drift, draw;
const c = ctx,
  paper = "#fbfaf6";
async function start() {
  const sources = { city: "./city.webp" };
  await Promise.all(
    Object.entries(sources).map(async ([k, u]) => {
      const img = new Image();
      img.src = u;
      await img.decode();
      images[k] = img;
    }),
  );
  city = images.city;
  draw = collage;
}
function frame(t) {
  c.save();
  c.imageSmoothingQuality = "high";
  c.fillStyle = paper;
  c.fillRect(0, 0, 1200, 630);
  draw(t);
  c.restore();
  return canvas.toDataURL("image/jpeg", 0.967);
}
function collage(t) {
  const a = t * tau;
  travel = 65 * Math.sin(a);
  drift = 0.5 - 0.5 * Math.cos(a);
  c.translate(0, -22);
  scrapScene(1, 1, 1);
}
