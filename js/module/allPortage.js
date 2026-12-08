const paragraphe = document.querySelectorAll(".body-portage .box-1 p");
const box = document.querySelectorAll(".body-portage .box");
const input = document.querySelector("#input-search");
const btnSearch = document.querySelector(".btn-search");

async function getName() {
  const url = await fetch("../data/apkvision7.json");
  const resp = await url.json();
  // console.log(resp);
  const allGames = resp.games;
  afficheAll(allGames);

  function afficheAll(list) {
    const card = document.querySelectorAll(".body-portage .box-1");
    const modele = card[0];
    const container = modele.parentElement;
    console.log(container);
    console.log(card);
    console.log(modele);

    card.forEach((carte, index) => {
      // carte.classList.add("reveal")
      if (index > 0) carte.remove();
    });

    list.forEach((jeu, index) => {
      let cart;
      if (index === 0) {
        cart = modele;
      } else {
        cart = modele.cloneNode(true);
        container.appendChild(cart);
      }
      console.log(cart);
      cart.querySelector("p").textContent = jeu.title;
      cart.dataset.id = jeu.id;
      cart.onclick = (e) => {
        e.preventDefault()
        input.value = "";
        window.location.href = `../page/detail.html?id=${jeu.id}`;
      };
      const im = cart.querySelector(".box");
      im.style.backgroundImage = `url("${jeu.thumbnail}")`;
      im.style.backgroundRepeat = "no-repeat";
      im.style.backgroundSize = "cover";
      im.style.position = "relative";
      im.style.overflow = "hidden";


      const newGame = cart.querySelector(".new");
      const statutnew = jeu.new_game_status;
      if (statutnew) {
        newGame.classList.add("active");
        newGame.textContent = "New";
        console.log(statutnew);
        console.log(newGame);
      } else {
        newGame.classList.remove("active");
      }
    });
  }

  function searchBox() {
    const mot = input.value.trim().toLowerCase();
    const noResp = document.querySelector(".noresp");
    const noResptxt = document.querySelector(".noresp p");
    const result = allGames.filter((gameF) => {
      return gameF.title.toLowerCase().includes(mot);
    });
    if (!mot) {
      noResp.classList.add("active");
      noResptxt.textContent = "Please enter the name of a game";
      afficheAll(allGames);
      return;
    }
    if (result.length === 0) {
      noResp.classList.add("active");
      noResptxt.textContent = "No result";
      afficheAll(allGames);
      return;
    }
    noResp.classList.remove("active");
    afficheAll(result);
  }
  btnSearch.addEventListener("click", searchBox);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      searchBox();
    }
  });
}
getName();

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
      burgMenuChange.style.margin;
    }
  }
}
burgMen();
