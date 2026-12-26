// La page : elle envoie la demande à Python, puis dessine la réponse.
// Tous les calculs sont faits en Python (dossier ou_acheter) : sur l'ordinateur
// avec « python main.py », ou dans le navigateur pour le site en ligne.
"use strict";

const PYODIDE = {
  adresse: "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/",
  empreinte: "sha256-1OHg8GwpFi6t8MPzI8dGiEJCslfR+qlHYEQqSskp6aE=",
};
const FICHIERS_PYTHON = ["__init__.py", "config.py", "budget.py", "conseils.py", "estimation.py", "service.py"];

const CLES_MIN_LISTE = 5;
const COMMUNES_PAR_PAGE = 8;
const ATTENTE_SAISIE = 300; // millisecondes, pour ne pas chercher à chaque touche

// Du plus grand au plus petit : on prend la première ligne qui convient.
const COULEURS = [
  { min: 10, variable: "--cles-10", texte: "10 clés" },
  { min: 7, variable: "--cles-7", texte: "7 à 9" },
  { min: 4, variable: "--cles-4", texte: "4 à 6" },
  { min: 1, variable: "--cles-1", texte: "1 à 3" },
  { min: 0, variable: "--cles-0", texte: "0 clé" },
];
const INCONNU = { variable: "--cles-inconnu", texte: "Pas assez de ventes" };

// Quelques villes affichées sur la carte pour se repérer.
const REPERES = {
  Paris: [48.857, 2.343],
  Versailles: [48.804, 2.13],
  Meaux: [48.957, 2.888],
  Melun: [48.541, 2.66],
  Cergy: [49.038, 2.065],
  Rambouillet: [48.644, 1.829],
  Provins: [48.56, 3.299],
  Étampes: [48.435, 2.161],
};

const element = (id) => document.getElementById(id);
const euros = (nombre) => `${Math.round(nombre).toLocaleString("fr-FR")} €`;
const couleur = ({ variable }) =>
  getComputedStyle(document.documentElement).getPropertyValue(variable).trim();
const classe = (cles) =>
  cles === null ? INCONNU : COULEURS.find((niveau) => cles >= niveau.min);

let codes = new Map(); // nom affiché -> code de la commune
let resultats = new Map(); // code -> résultat de la commune
let selection = null; // code de la commune choisie
let nombreAffiche = COMMUNES_PAR_PAGE;
let servicePython = null; // seulement pour le site en ligne
let numeroRecherche = 0;
let carte = null;
let contours = null;

/** Crée un élément. Le texte n'est jamais lu comme du HTML : c'est plus sûr. */
function creer(balise, texte = "", nomClasse = "") {
  const nouveau = document.createElement(balise);
  nouveau.textContent = texte;
  if (nomClasse) nouveau.className = nomClasse;
  return nouveau;
}

async function telecharger(adresse) {
  const reponse = await fetch(adresse);
  if (!reponse.ok) throw new Error(`Fichier introuvable : ${adresse}`);
  return reponse.text();
}

/** Installe Python dans la page, avec le même code que sur l'ordinateur. */
async function demarrerPython() {
  const script = creer("script");
  script.src = `${PYODIDE.adresse}pyodide.js`;
  script.integrity = PYODIDE.empreinte;
  script.crossOrigin = "anonymous";
  const pret = new Promise((reussite, echec) => {
    script.onload = reussite;
    script.onerror = echec;
  });
  document.head.append(script);

  const [donnees, codesPython] = await Promise.all([
    telecharger("donnees/service.json"),
    Promise.all(FICHIERS_PYTHON.map((nom) => telecharger(`ou_acheter/${nom}`))),
    pret,
  ]);
  const python = await loadPyodide({ indexURL: PYODIDE.adresse });
  python.FS.mkdir("ou_acheter");
  FICHIERS_PYTHON.forEach((nom, i) => python.FS.writeFile(`ou_acheter/${nom}`, codesPython[i]));
  servicePython = python.pyimport("ou_acheter.service").importer(donnees);
}

/** Pose une question à Python, dans la page ou sur l'ordinateur. */
async function demander(adresse) {
  let reussite;
  let texte;
  if (servicePython) {
    const reponse = servicePython.repondre(`/${adresse}`);
    reussite = reponse.get(0) === 200;
    texte = reponse.get(1);
    reponse.destroy();
  } else {
    const reponse = await fetch(adresse);
    reussite = reponse.ok;
    texte = await reponse.text();
  }
  const contenu = JSON.parse(texte);
  if (!reussite) throw new Error(contenu.erreur);
  return contenu;
}

function afficherMessage(texte, erreur = false) {
  element("message").textContent = texte;
  element("message").classList.toggle("erreur", erreur);
}

function dessinerCles(nombre) {
  const cles = creer("span", "", "cles");
  cles.setAttribute("role", "img");
  cles.setAttribute("aria-label", `${nombre} clé${nombre > 1 ? "s" : ""} sur 10`);
  for (let i = 0; i < 10; i += 1) {
    cles.append(creer("span", "🔑", i < nombre ? "" : "manquante"));
  }
  return cles;
}

function dessinerListe() {
  const trouvees = [...resultats.values()].filter(({ cles }) => cles >= CLES_MIN_LISTE);
  const lignes = trouvees.slice(0, nombreAffiche).map((commune) => {
    const bouton = creer("button");
    bouton.type = "button";
    bouton.append(
      creer("span", commune.nom, "nom"),
      creer("span", `${commune.distance_km.toLocaleString("fr-FR")} km`, "discret"),
      dessinerCles(commune.cles),
      creer("span", `≈ ${euros(commune.prix_median)}`, "discret"),
    );
    bouton.addEventListener("click", () => choisir(commune.code, true));
    const ligne = creer("li");
    ligne.append(bouton);
    return ligne;
  });
  element("liste").replaceChildren(...lignes);
  element("plus").hidden = trouvees.length <= nombreAffiche;

  const nombre = trouvees.length;
  afficherMessage(
    nombre === 0
      ? "Aucune commune n'atteint 5 clés. Essayez une surface plus petite ou un budget plus grand."
      : `${nombre} commune${nombre > 1 ? "s" : ""} à votre portée : 5 clés sur 10 ou plus.`,
  );
}

/** Résume le changement proposé : « Avec 5 m² de moins ». */
function nommerConseil({ champ, valeur }) {
  if (champ === "type") return valeur === "Maison" ? "Avec une maison" : "Avec un appartement";
  const ecart = Math.abs(valeur - Number(element(champ).value));
  return champ === "surface"
    ? `Avec ${ecart.toLocaleString("fr-FR")} m² de moins`
    : `Avec ${euros(ecart)} de plus`;
}

function dessinerConseils(conseils) {
  element("conseils").hidden = conseils.length === 0;
  element("liste-conseils").replaceChildren(
    ...conseils.map((conseil) => {
      const { communes_en_plus: gain, exemple, distance_km: distance } = conseil;
      const bouton = creer("button");
      bouton.type = "button";
      bouton.append(
        creer("strong", nommerConseil(conseil)),
        creer(
          "span",
          `${gain} commune${gain > 1 ? "s" : ""} de plus. ` +
            `La plus proche : ${exemple}, à ${distance.toLocaleString("fr-FR")} km.`,
        ),
      );
      bouton.addEventListener("click", async () => {
        element(conseil.champ).value = conseil.valeur;
        await chercher();
        element("message").focus(); // le bouton a disparu : on repart du résultat
      });
      const ligne = creer("li");
      ligne.append(bouton);
      return ligne;
    }),
  );
}

function dessinerFiche() {
  const commune = resultats.get(selection);
  element("fiche").hidden = !commune;
  if (!commune) return;

  const contenu = [creer("h2", commune.nom)];
  if (commune.cles === null) {
    contenu.push(
      creer("p", `Seulement ${commune.ventes} vente(s) comparable(s) en 2024 : pas assez pour répondre.`),
    );
  } else {
    contenu.push(
      dessinerCles(commune.cles),
      creer("p", `${commune.dans_budget} logements sur ${commune.ventes} étaient dans votre budget.`),
      creer("p", `Prix du milieu pour votre surface : ${euros(commune.prix_median)}, hors frais de notaire.`),
    );
    const manque = commune.budget_conseille - Number(element("budget").value);
    if (commune.cles < CLES_MIN_LISTE && manque > 0) {
      contenu.push(
        creer(
          "p",
          `💡 Pour ${CLES_MIN_LISTE} clés ici : ${euros(commune.budget_conseille)} de budget total, ` +
            `soit ${euros(manque)} de plus.`,
        ),
      );
    }
  }
  const lien = creer("button", "Estimer un bien ici", "lien");
  lien.type = "button";
  lien.addEventListener("click", () => {
    element("bien-commune").value = commune.nom;
    element("bien-type").value = element("type").value;
    element("bien-surface").value = element("surface").value;
    element("resultat-estimation").replaceChildren();
    element("estimation").scrollIntoView();
    element("bien-prix").focus({ preventScroll: true });
  });
  element("fiche").replaceChildren(...contenu, lien);
}

const evolution = (pourcent) => `${pourcent > 0 ? "+" : ""}${pourcent} %`;

/** Dessine la fourchette, le prix du milieu et, s'il existe, le prix de l'annonce. */
function dessinerEchelle({ bas, milieu, haut, avis }) {
  const prix = [bas, haut, avis?.prix_demande ?? milieu];
  const marge = (haut - bas) * 0.15 + 1;
  const debut = Math.min(...prix) - marge;
  const etendue = Math.max(...prix) + marge - debut;
  const position = (valeur) => `${(100 * (valeur - debut)) / etendue}%`;

  const echelle = creer("div", "", "echelle");
  echelle.setAttribute("aria-hidden", "true"); // tout est écrit dans le texte
  const fourchette = creer("span", "", "fourchette");
  fourchette.style.left = position(bas);
  fourchette.style.width = `${(100 * (haut - bas)) / etendue}%`;
  const trait = creer("span", "", "milieu");
  trait.style.left = position(milieu);
  echelle.append(fourchette, trait);
  if (avis) {
    const annonce = creer("span", "", "annonce");
    annonce.style.left = position(avis.prix_demande);
    echelle.append(annonce);
  }
  return echelle;
}

function redigerAvis({ prix_demande: prix, position, ecart_pourcent: ecart }) {
  const comparaison =
    ecart === 0
      ? "comme le prix du milieu"
      : `${Math.abs(ecart)} % ${ecart > 0 ? "de plus" : "de moins"} que le prix du milieu`;
  const conclusions = {
    "en dessous": "C'est rare à ce prix : demandez pourquoi (travaux, logement occupé…).",
    dedans: "C'est dans la fourchette des ventes comparables.",
    "au-dessus": "C'est cher : vérifiez ce qui le justifie (état, étage, vue), ou négociez.",
  };
  return `⚫ Annonce à ${euros(prix)}, ${comparaison}. ${conclusions[position]}`;
}

function dessinerEstimation(estimation, commune) {
  const { ventes, nombre_communes: nombre, distance_km: distance } = estimation;
  const contenu = [
    creer("p", `≈ ${euros(estimation.milieu)}`, "prix"),
    creer("p", `Fourchette : de ${euros(estimation.bas)} à ${euros(estimation.haut)}, hors frais de notaire.`),
    dessinerEchelle(estimation),
  ];
  if (estimation.avis) contenu.push(creer("p", redigerAvis(estimation.avis)));
  contenu.push(
    creer(
      "p",
      distance === 0
        ? `D'après ${ventes} ventes comparables dans la commune.`
        : `Trop peu de ventes sur place : on a élargi à ${ventes} ventes comparables, ` +
            `dans ${nombre} commune${nombre > 1 ? "s" : ""}, jusqu'à ${distance.toLocaleString("fr-FR")} km.`,
      "discret",
    ),
  );
  if (estimation.evolution) {
    const { prix_avant: avant, prix_apres: apres, pourcent } = estimation.evolution;
    contenu.push(
      creer(
        "p",
        `${commune}, prix médian au m² : ${euros(avant)} en 2023, ${euros(apres)} en 2024 ` +
          `(environ ${evolution(pourcent)}).`,
        "discret",
      ),
    );
  }
  element("resultat-estimation").replaceChildren(...contenu);
}

async function estimer() {
  if (codes.size === 0) {
    element("resultat-estimation").textContent = "Les ventes se chargent, réessayez dans un instant.";
    return;
  }
  const commune = element("bien-commune").value;
  const demande = new URLSearchParams({
    commune: codes.get(commune) ?? "",
    type: element("bien-type").value,
    surface: element("bien-surface").value,
  });
  if (element("bien-prix").value) demande.set("prix", element("bien-prix").value);
  try {
    dessinerEstimation(await demander(`api/estimation?${demande}`), commune);
  } catch (erreur) {
    element("resultat-estimation").replaceChildren(creer("p", erreur.message, "erreur"));
  }
}

function dessinerEvolutionRegion(region) {
  element("evolution-region").replaceChildren(
    ...Object.entries(region).map(([type, { prix_avant: avant, prix_apres: apres, pourcent }]) => {
      const ligne = creer("tr");
      ligne.append(
        creer("td", `${type}s`),
        creer("td", euros(avant)),
        creer("td", euros(apres)),
        creer("td", evolution(pourcent)),
      );
      return ligne;
    }),
  );
}

function style(contour) {
  const { code } = contour.properties;
  const commune = resultats.get(code);
  const choisie = code === selection;
  const connue = commune && commune.cles !== null;
  return {
    fillColor: couleur(classe(commune ? commune.cles : null)),
    fillOpacity: 1,
    color: choisie ? "#191919" : connue ? "#ffffff" : "#c3c9d2",
    weight: choisie ? 3 : 0.6,
  };
}

function colorierCarte() {
  if (!contours) return;
  contours.setStyle(style);
  contours.eachLayer((zone) => {
    if (zone.feature.properties.code === selection) zone.bringToFront();
  });
}

function choisir(code, zoomer = false) {
  selection = code;
  dessinerFiche();
  colorierCarte();
  if (!zoomer) return;
  // Sur téléphone, la carte et la fiche sont plus haut que la liste.
  element("resultats").scrollIntoView();
  if (!contours) return;
  contours.eachLayer((zone) => {
    if (zone.feature.properties.code === code) carte.fitBounds(zone.getBounds(), { maxZoom: 12 });
  });
}

function decrire(zone) {
  const commune = resultats.get(zone.feature.properties.code);
  if (!commune) return "";
  const bulle = creer("div");
  const reponse =
    commune.cles === null ? INCONNU.texte : `${commune.cles} clé${commune.cles > 1 ? "s" : ""} sur 10`;
  bulle.append(creer("strong", commune.nom), creer("div", reponse));
  return bulle;
}

async function dessinerCarte() {
  // Sans internet, la carte ne peut pas s'afficher, mais la liste fonctionne.
  if (!window.L) {
    element("carte").textContent = "La carte a besoin d'internet. La liste fonctionne quand même.";
    return;
  }
  element("carte").textContent = "Chargement de la carte…";
  const donnees = JSON.parse(await telecharger("donnees/carte.json"));
  element("carte").textContent = "";
  carte = L.map("carte", { preferCanvas: true, zoomSnap: 0.25, minZoom: 7 });
  carte.attributionControl.setPrefix(false);
  contours = L.geoJSON(donnees, {
    style,
    onEachFeature: (contour, zone) => zone.on("click", () => choisir(contour.properties.code)),
  })
    .bindTooltip(decrire, { sticky: true })
    .addTo(carte);
  carte.fitBounds(contours.getBounds());

  for (const [nom, position] of Object.entries(REPERES)) {
    L.tooltip({ permanent: true, direction: "center", className: "repere", interactive: false })
      .setLatLng(position)
      .setContent(nom)
      .addTo(carte);
  }
}

function dessinerLegende() {
  const niveaux = [INCONNU, ...[...COULEURS].reverse()];
  element("legende").replaceChildren(
    ...niveaux.map((niveau) => {
      const ligne = creer("li");
      const pastille = creer("span", "", "pastille");
      pastille.style.backgroundColor = couleur(niveau);
      ligne.append(pastille, niveau.texte);
      return ligne;
    }),
  );
}

async function chercher() {
  if (codes.size === 0) return; // les données arrivent : la recherche partira juste après
  numeroRecherche += 1;
  const numero = numeroRecherche;
  const demande = new URLSearchParams({
    budget: element("budget").value,
    surface: element("surface").value,
    type: element("type").value,
    depart: codes.get(element("depart").value) ?? "",
  });
  try {
    const reponse = await demander(`api/recherche?${demande}`);
    if (numero !== numeroRecherche) return; // une recherche plus récente est partie
    resultats = new Map(reponse.communes.map((commune) => [commune.code, commune]));
    nombreAffiche = COMMUNES_PAR_PAGE;
    element("frais").textContent =
      `Dont environ ${euros(reponse.frais)} de frais de notaire : ` +
      `il reste ${euros(reponse.prix_max)} pour le logement.`;
    element("resultats").hidden = false;
    dessinerListe();
    dessinerConseils(reponse.conseils);
    dessinerFiche();
    colorierCarte();
  } catch (erreur) {
    if (numero !== numeroRecherche) return;
    // On cache les anciens résultats : ils ne répondent plus à la demande.
    element("resultats").hidden = true;
    element("conseils").hidden = true;
    element("frais").textContent = "";
    afficherMessage(erreur.message, true);
  }
}

async function demarrer() {
  if (document.documentElement.dataset.python === "navigateur") {
    afficherMessage("Préparation des ventes… quelques secondes la première fois.");
    await demarrerPython();
  }
  const accueil = await demander("api/accueil");
  codes = new Map(accueil.communes.map(({ nom, code }) => [nom, code]));
  element("communes").replaceChildren(
    ...accueil.communes.map(({ nom }) => {
      const option = creer("option");
      option.value = nom;
      return option;
    }),
  );
  element("plus-cheres").replaceChildren(
    ...accueil.plus_cheres.map((commune) => {
      const ligne = creer("tr");
      ligne.append(
        creer("td", commune.commune),
        creer("td", euros(commune.prix_m2_median)),
        creer("td", commune.nombre_ventes.toLocaleString("fr-FR")),
      );
      return ligne;
    }),
  );
  dessinerEvolutionRegion(accueil.evolution_region);
  dessinerLegende();
  await chercher();
  // Une carte en panne ne doit pas bloquer le reste du site.
  dessinerCarte().catch(() => {
    element("carte").textContent = "La carte n'a pas pu se charger. La liste fonctionne quand même.";
  });
}

/** Réagit aux saisies. Appelé tout de suite, même si les données chargent encore. */
function ecouterUtilisateur() {
  let minuteur;
  element("formulaire").addEventListener("input", (evenement) => {
    clearTimeout(minuteur);
    // Pendant que l'on tape un nom de commune, on attend qu'il soit complet.
    if (evenement.target.id === "depart" && !codes.has(evenement.target.value)) return;
    minuteur = setTimeout(chercher, ATTENTE_SAISIE);
  });
  element("formulaire").addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    chercher();
  });
  // Un nom de commune mal écrit n'est signalé qu'en quittant le champ.
  element("depart").addEventListener("change", chercher);
  // Un clic sélectionne l'ancien nom : on peut taper le nouveau tout de suite.
  element("depart").addEventListener("focus", (evenement) => evenement.target.select());
  element("formulaire-estimation").addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    estimer();
  });
  // Un résultat ne doit jamais rester affiché à côté d'une autre demande.
  element("formulaire-estimation").addEventListener("input", () => {
    element("resultat-estimation").replaceChildren();
  });
  element("plus").addEventListener("click", () => {
    nombreAffiche += COMMUNES_PAR_PAGE;
    dessinerListe();
  });
}

ecouterUtilisateur();
demarrer().catch(() => afficherMessage("Le site n'a pas pu démarrer. Vérifiez votre connexion, puis rechargez la page.", true));
