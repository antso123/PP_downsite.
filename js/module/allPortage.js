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
        e.preventDefault();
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

  let jeuxActu = allGames;
  console.log(jeuxActu);
  
  function searchBox() {
    const mot = input.value.trim().toLowerCase();
    const noResp = document.querySelector(".noresp");
    const noResptxt = document.querySelector(".noresp p");
    const result = jeuxActu.filter((gameF) => {
      return  gameF.title.toLowerCase().includes(mot);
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

  const action = allGames.filter((ac) => ac.genre === "action");
  console.log(action);
  const btnAction = document.querySelector(".action");
  const allbtn = document.querySelectorAll(".genre-list li");

  btnAction.addEventListener("click", () => {
    jeuxActu = action;
    afficheAll(action);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnAction.classList.add("active");
  });
  console.log(action);

  const btnAll = document.querySelector(".all");
  btnAll.addEventListener("click", () => {
    jeuxActu = allGames
    afficheAll(allGames);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnAll.classList.add("active");
  });

  const adventure = allGames.filter((ac) => ac.genre === "adventure");
  const btnAdventure = document.querySelector(".adventure");
  btnAdventure.addEventListener("click", () => {
    jeuxActu = adventure;
    afficheAll(adventure);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnAdventure.classList.add("active");
  });

  const rolePlay = allGames.filter((ac) => ac.genre === "role-playing");
  const btnRlp = document.querySelector(".role-playing");
  btnRlp.addEventListener("click", () => {
    jeuxActu = rolePlay;
    afficheAll(rolePlay);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnRlp.classList.add("active");
  });

  const simulation = allGames.filter((ac) => ac.genre === "simulation");
  const btnSimulation = document.querySelector(".simulation");
  btnSimulation.addEventListener("click", () => {
    jeuxActu = simulation;
    afficheAll(simulation);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnSimulation.classList.add("active");
  });

  const strategy = allGames.filter((ac) => ac.genre === "strategy");
  const btnStrategy = document.querySelector(".strategy");
  btnStrategy.addEventListener("click", () => {
    jeuxActu = strategy;
    afficheAll(strategy);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnStrategy.classList.add("active");
  });

  const racing = allGames.filter((ac) => ac.genre === "racing");
  const btnRacing = document.querySelector(".racing");
  btnRacing.addEventListener("click", () => {
    jeuxActu = racing;
    afficheAll(racing);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnRacing.classList.add("active");
  });

  const sports = allGames.filter((ac) => ac.genre === "sports");
  const btnSports = document.querySelector(".sports");
  btnSports.addEventListener("click", () => {
    jeuxActu = sports;
    afficheAll(sports);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnSports.classList.add("active");
  });

  const arcade = allGames.filter((ac) => ac.genre === "arcade");
  const btnArcade = document.querySelector(".arcade");
  btnArcade.addEventListener("click", () => {
    jeuxActu = arcade;
    afficheAll(arcade);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnArcade.classList.add("active");
  });

  const casual = allGames.filter((ac) => ac.genre === "casual");
  const btnCasual = document.querySelector(".casual");
  btnCasual.addEventListener("click", () => {
    jeuxActu = casual;
    afficheAll(casual);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnCasual.classList.add("active");
  });

  const puzzle = allGames.filter((ac) => ac.genre === "puzzle");
  const btnPuzzle = document.querySelector(".puzzle");
  btnPuzzle.addEventListener("click", () => {
    jeuxActu = puzzle;
    afficheAll(puzzle);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnPuzzle.classList.add("active");
  });

  const horror = allGames.filter((ac) => ac.genre === "Horror");
  const btnHorror = document.querySelector(".Horror");
  btnHorror.addEventListener("click", () => {
    jeuxActu = horror;
    afficheAll(horror);
    allbtn.forEach((el) => {
      el.classList.remove("active");
    });
    btnHorror.classList.add("active");
  });

  // const adventure = ;
  // const rolepPlaying = ;
  // const simulation = ;
  // const strategy = ;
  // const racing = ;
  // const sports = ;
  // const arcade = ;
  // const puzzle = ;
  // const Horror = ;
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