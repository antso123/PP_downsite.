async function getDetail() {
  const id = Number(new URLSearchParams(window.location.search).get("id"));
  const url = await fetch("../data/apkvision7.json");
  const resp = await url.json();
  // console.log(resp);
  const allGames = resp.games;
  const jeu = allGames.find((game) => {
    return game.id === id;
  });
  if (!jeu) {
    document.querySelector(".d-title").textContent = "Introuvable";
    return;
  }
  // background-repeat: no-repeat;
  // background-size: contain;
  // height: 300px;
  document.title = jeu.title;

  const box1 = document.querySelector(".box-img-1");
  // const img1 = jeu.images[0]
  box1.style.backgroundImage = `url("${jeu.images[0]}")`;
  box1.style.backgroundRepeat = "no-repeat";
  box1.style.backgroundSize = "100%";
  box1.onclick = () => {
    window.location.href = `${jeu.images[0]}`;
  };

  const box2 = document.querySelector(".box-img-2");
  box2.style.backgroundImage = `url("${jeu.images[1]}")`;
  box2.style.backgroundRepeat = "no-repeat";
  box2.style.backgroundSize = "100%";
  box2.onclick = () => {
    window.location.href = `${jeu.images[1]}`;
  };

  const box3 = document.querySelector(".box-img-3");
  box3.style.backgroundImage = `url("${jeu.images[2]}")`;
  box3.style.backgroundRepeat = "no-repeat";
  box3.style.backgroundSize = "100%";
  box3.onclick = () => {
    window.location.href = `${jeu.images[2]}`;
  };

  const box4 = document.querySelector(".box-img-4");
  box4.style.backgroundImage = `url("${jeu.images[3]}")`;
  box4.style.backgroundRepeat = "no-repeat";
  box4.style.backgroundSize = "100%";
  box4.onclick = () => {
    window.location.href = `${jeu.images[3]}`;
  };
  console.log(box1);
  console.log(jeu.images[0]);

  document.querySelector("#d-img").style.backgroundImage =
    `url("${jeu.thumbnail}")`;
  document.querySelector("#d-img").style.backgroundRepeat = "no-repeat";
  document.querySelector("#d-img").style.backgroundSize = "cover";
  document.querySelector(".d-title").textContent = jeu.title || "Inconnu";
  document.querySelector(".d-version").textContent = jeu.version || "Inconnu";
  document.querySelector(".d-edition").textContent = jeu.edition || "Inconnu";
  document.querySelector(".d-size").textContent =
    `Emulator : ${jeu.download_size || "Inconnu"}`;

  const sizeZip = jeu.download_links?.find((s) => s.type === "zip");
  const tailleZip = sizeZip ? sizeZip.size : null;
  console.log(tailleZip);

  const sizedll = jeu.download_links?.find((s) => s.type === "dll");
  const tailledll = sizedll ? sizedll.size : null;
  console.log(tailledll);

  const sizeRar = jeu.download_links?.find((s) => s.type === "rar");
  const tailleRar = sizeRar ? sizeRar.size : null;
  console.log(tailleRar);

  const size7Z = jeu.download_links?.find((s) => s.type === "7z");
  const taille7Z = size7Z ? size7Z.size : null;
  console.log(taille7Z);

  const sizeObb = jeu.download_links?.find((s) => s.type === "obb");
  const tailleObb = sizeObb ? sizeObb.size : null;
  console.log(tailleObb);

  const sizeOther = jeu.download_links?.find((s) => s.type === "other");
  const tailleOther = sizeOther ? sizeOther.size : null;
  console.log(tailleOther);

  const afficheObb = document.querySelector(".d-obb");
  const affichedll = document.querySelector(".d-dll");
  console.log(affichedll);
  const downObb = document.querySelector(".download-obb button");
  const downEmu = document.querySelector(".download-emu button");
  const downDll = document.querySelector(".download-dll button");
  console.log(downDll);

  if (tailledll === null) {
    downDll.style.display = "none";
  }

  if (tailleObb) {
    afficheObb.textContent = `OBB/CACHE : ${tailleObb}`;
    afficheObb.style.display = "";
  } else if (
    tailleObb === null &&
    tailleZip === null &&
    tailleOther === null &&
    taille7Z &&
    tailleRar === null &&
    tailledll === null
  ) {
    afficheObb.style.display = "";
    afficheObb.textContent = `7Z : ${taille7Z}`;
    affichedll.style.display = "none";
  } else if (
    tailleObb === null &&
    tailleZip &&
    tailleOther === null &&
    taille7Z === null &&
    tailleRar === null &&
    tailledll === null
  ) {
    afficheObb.textContent = `ZIP : ${tailleZip}`;
    affichedll.style.display = "none";
  } else if (
    tailleObb === null &&
    tailleZip === null &&
    tailleOther &&
    taille7Z === null &&
    tailleRar === null &&
    tailledll === null
  ) {
    afficheObb.textContent = `ISO : ${tailleOther}`;
    affichedll.style.display = "none";
  } else if (
    tailleObb === null &&
    tailleZip === null &&
    tailleOther === null &&
    taille7Z === null &&
    tailleRar &&
    tailledll === null
  ) {
    afficheObb.textContent = `RAR : ${tailleRar}`;
    affichedll.style.display = "none";
  } else if (
    taille7Z === null &&
    tailleObb === null &&
    tailledll &&
    tailleZip &&
    tailleOther === null &&
    tailleRar === null
  ) {
    afficheObb.textContent = `ZIP : ${tailleZip}`;
    affichedll.classList.add("active");
    affichedll.textContent = `Dll : ${tailledll}`;
  } else {
    downEmu.classList.add("active");
    afficheObb.style.display = "none";
  }

  document.querySelector(".d-detail").textContent = jeu.description;
  document.querySelector(".d-value-true").textContent =
    `Note : ${jeu.rating.value}`;
  document.querySelector(".d-vote-true").textContent =
    `Vote : ${jeu.rating.votes}`;
  document.querySelector(".d-osversion span").textContent =
    jeu.min_config.os_version;
  document.querySelector(".d-other span").textContent =
    jeu.min_config.other_requirements[0];

  const linksObb = jeu.download_links?.filter((item) => item.type === "obb");
  const linksZip = jeu.download_links?.filter((item) => item.type === "zip");
  const links7z = jeu.download_links?.filter((item) => item.type === "7z");
  const linksIso = jeu.download_links?.filter((item) => item.type === "other");
  const linksRar = jeu.download_links?.filter((item) => item.type === "rar");
  const linksDll = jeu.download_links?.filter((item) => item.type === "dll");
  console.log(linksDll);

  const linksObbNull = jeu.obb_missing;
  const linksZipNull = jeu.has_data_files;
  const linksApks = jeu.download_links?.find((item) => item.type === "apk");
  console.log(linksApks.size);

  if (linksZipNull === true) {
    downObb.style.display = "block";
  } else {
    downObb.style.display = "none";
  }
  // console.log(linksObbNull);
  // console.log(afficheObb);

  downObb.addEventListener("click", (e) => {
    e.preventDefault();
    window.location.href =
      linksObb[0]?.url ||
      linksZip[0]?.url ||
      links7z[0]?.url ||
      linksIso[0]?.url ||
      linksRar[0]?.url;
  });
  // Seulement sur vercel pas sur localhost
  downEmu.addEventListener("click", () => {
    window.location.href =
      "../api/downapk?url=" + encodeURIComponent(linksApks?.url);
  });
  downDll.addEventListener("click", () => {
    window.location.href = linksDll[0].url;
  });
  console.log(linksDll[0].url);

  console.log(linksObb[0].final_url);
  console.log(linksApks.final_url);
}
getDetail();

const ratio = 0.6;
const options = {
  root: null,
  rootMargin: "0px",
  threshold: ratio,
};
const handleIntersect = function (entries, observer) {
  entries.forEach((entry) => {
    if (entry.intersectionRatio > ratio) {
      entry.target.classList.add("reveal-visible");
      observer.unobserve(entry.target);
    }
  });
  console.log("handleIntersect");
};

const observer = new IntersectionObserver(handleIntersect, options);
const revealElSpect = document.querySelectorAll('[class*="reveal-"], .reveal');
revealElSpect.forEach((el) => {
  observer.observe(el);
});

const btnTop = document.querySelector(".control-top");
window.addEventListener("scroll", asignTop);
btnTop.addEventListener("click", scrollToTop);

function asignTop() {
  if (window.scrollY > 300) {
    btnTop.classList.add("active");
  } else {
    btnTop.classList.remove("active");
  }
}
function scrollToTop(e) {
  e.preventDefault();
  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
};
