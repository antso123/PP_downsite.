const paragraphe = document.querySelectorAll(".body-portage .box-1 p");
const box = document.querySelectorAll(".body-portage .box");
const box1 = document.querySelectorAll(".body-portage .box-1");

async function getName() {
  const url = await fetch("./data/apkvision7.json");
  const resp = await url.json();
  // console.log(resp);
  createName(resp);
}
getName();

function createName(data) {
  const jeu = data.games;
  const bestGame = jeu.filter((best) => parseFloat(best.rating.value) >= 4.0);
  const newGame = jeu.filter((best) => best.new_game_status === true);
  console.log(newGame);
  paragraphe.forEach((p, index) => {
    if (bestGame[index]) {
      p.textContent = bestGame[index].title;
    }
  });
  box.forEach((im, index) => {
    if (!jeu) return;
    if (bestGame[index] && bestGame[index].thumbnail) {
      im.style.backgroundImage = `url("${bestGame[index].thumbnail}")`;
      im.style.backgroundRepeat = "no-repeat";
      im.style.backgroundSize = "cover";
      im.style.position = "relative";
      im.style.overflow = "hidden";
    }
    if (newGame[index]) {
        const span = document.createElement("span");
        span.setAttribute("class", "new");
        span.textContent = "New";
        im.append(span);
        console.log(span);
        span.classList.add("active");
      // const newStatut = im.querySelector(".new")
    }
  });
  box1.forEach((card, i) => {
    if (!bestGame[i]) {
      return;
    }
    card.dataset.id = bestGame[i].id;
    card.onclick = () => {
      window.location.href = `./page/detail.html?id=${bestGame[i].id}`;
    };
  });
}

function burgMen() {
  const hiddenBox = document.querySelector(".hidden-box");
  const burgMenu = document.querySelector(".burger-menu");
  const burgMenuChange = document.querySelector(".menu-burger");
  console.log(burgMenu);

  burgMenu.addEventListener("click", toggleBurger);

  function toggleBurger() {
    hiddenBox.classList.toggle("active");
    if (hiddenBox.classList.contains("active")) {
      burgMenuChange.src = `../assets/img/cross-svgrepo-com (2).svg`;
    } else {
      burgMenuChange.src = "../assets/img/menu-alt-03-svgrepo-com (1).svg";
    }
  }
}
burgMen();
