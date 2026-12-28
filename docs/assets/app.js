"use strict";
/* Générateur vidéo produit — 100 % navigateur.
   Aucune donnée saisie n'est envoyée : connect-src 'none' dans la CSP.
   Bornes anti-abus / anti-gel : durée <= 8 s, 720p, 1 génération à la
   fois, pause de 10 s entre deux générations, 12 générations par heure
   et par onglet (compteur en mémoire seulement, rien n'est stocké). */
(function () {
  var FORMATS = {
    vertical: { w: 720, h: 1280 },
    carre: { w: 720, h: 720 },
    horizontal: { w: 1280, h: 720 }
  };
  var DUREES = [4, 6, 8];
  var PAUSE_MS = 10000;
  var MAX_PAR_HEURE = 12;
  var FPS = 30;

  var $ = function (id) { return document.getElementById(id); };
  var bouton = $("generer"), etat = $("etat"), barre = $("progression");
  var apercu = $("apercu"), poster = $("poster");
  var enCours = false, derniereFin = 0, historique = [];
  var sceneChargee = null, vue = null, glCanvas = null;

  function textePropre(valeur, max) {
    /* Texte dessiné au canvas uniquement (jamais inséré en HTML) :
       caractères de contrôle retirés, longueur bornée. */
    return String(valeur || "")
      .replace(/[\u0000-\u001F\u007F]/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, max);
  }
  function couleurSure(valeur, defaut) {
    return /^#[0-9a-fA-F]{6}$/.test(valeur || "") ? valeur : defaut;
  }
  function hexVersNombre(hex) { return parseInt(hex.slice(1), 16); }
  function melange(c1, c2, t) {
    function canal(a, b) { return Math.round(a + (b - a) * t); }
    var r = canal((c1 >> 16) & 255, (c2 >> 16) & 255);
    var g = canal((c1 >> 8) & 255, (c2 >> 8) & 255);
    var b = canal(c1 & 255, c2 & 255);
    return (r << 16) | (g << 8) | b;
  }
  function doux(t) { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); }

  function chargerScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { reject(new Error("chargement " + src)); };
      document.head.appendChild(s);
    });
  }
  function chargerScene() {
    if (!sceneChargee) {
      sceneChargee = chargerScript("assets/scene.js")
        .then(function () { return chargerScript("assets/viewer.js"); });
    }
    return sceneChargee;
  }

  function dessiner(ctx, W, H, t, duree, cfg) {
    var p = t / duree;
    /* Fond */
    var fond = ctx.createLinearGradient(0, 0, 0, H);
    fond.addColorStop(0, "#171512");
    fond.addColorStop(1, "#10261d");
    ctx.fillStyle = fond;
    ctx.fillRect(0, 0, W, H);
    /* Halo doré */
    var halo = ctx.createRadialGradient(W / 2, H * 0.46, 10, W / 2, H * 0.46, Math.max(W, H) * 0.42);
    halo.addColorStop(0, "rgba(212,175,55,0.30)");
    halo.addColorStop(1, "rgba(212,175,55,0)");
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, W, H);

    /* Produit 3D WebGL */
    var lift = doux((t - duree * 0.2) / (duree * 0.2)) -
               0.65 * doux((t - duree * 0.8) / (duree * 0.15));
    var pal = doux((t - duree * 0.45) / (duree * 0.2));
    var couleur = melange(cfg.c1, cfg.c2, pal);
    vue.draw({
      yaw: 0.35 + 2 * Math.PI * doux(Math.min(1, p * 1.04)),
      pitch: 0.14 + 0.2 * Math.sin(p * 2 * Math.PI),
      distance: 4.4,
      progress: Math.max(0, Math.min(1, lift)),
      colors: { shade: couleur }
    });
    var cote = Math.min(W, H) * (W > H ? 0.92 : 0.94);
    ctx.drawImage(glCanvas, (W - cote) / 2, H * 0.5 - cote / 2, cote, cote);

    /* Textes (canvas uniquement) */
    ctx.textAlign = "center";
    ctx.fillStyle = "#f5efe2";
    var tailleMarque = Math.round(Math.min(W, H) * 0.075);
    ctx.font = "600 " + tailleMarque + "px Georgia, serif";
    ctx.fillText(cfg.marque, W / 2, H * 0.10, W * 0.92);
    ctx.fillStyle = "#d4af37";
    ctx.fillRect(W / 2 - W * 0.08, H * 0.115, W * 0.16, Math.max(2, H * 0.003));

    var tailleTexte = Math.round(Math.min(W, H) * 0.042);
    ctx.font = "600 " + tailleTexte + "px system-ui, Arial, sans-serif";
    ctx.fillStyle = "#d4af37";
    ctx.fillText(cfg.titre, W / 2, H * 0.855, W * 0.92);
    ctx.fillStyle = "rgba(245,239,226,0.92)";
    ctx.font = "500 " + Math.round(tailleTexte * 0.85) + "px system-ui, Arial, sans-serif";
    ctx.fillText(cfg.argument, W / 2, H * 0.90, W * 0.92);
    if (cfg.prix) {
      ctx.fillStyle = "#f5efe2";
      ctx.font = "700 " + Math.round(tailleTexte * 1.15) + "px system-ui, Arial, sans-serif";
      ctx.fillText(cfg.prix, W / 2, H * 0.945, W * 0.92);
    }
    /* Barre de progression dorée */
    ctx.fillStyle = "#d4af37";
    ctx.fillRect(0, H - Math.max(4, H * 0.006), W * p, Math.max(4, H * 0.006));
  }

  function generer() {
    if (enCours) return;
    var maintenant = Date.now();
    historique = historique.filter(function (x) { return maintenant - x < 3600000; });
    if (historique.length >= MAX_PAR_HEURE) {
      etat.textContent = "Limite atteinte pour cette heure sur cet onglet " +
        "(protection de votre appareil). Réessayez plus tard.";
      return;
    }
    if (maintenant - derniereFin < PAUSE_MS) {
      var reste = Math.ceil((PAUSE_MS - (maintenant - derniereFin)) / 1000);
      etat.textContent = "Petite pause de protection : réessayez dans " + reste + " s.";
      return;
    }
    if (!window.MediaRecorder || !HTMLCanvasElement.prototype.captureStream) {
      etat.textContent = "Votre navigateur ne sait pas enregistrer de vidéo. " +
        "Essayez un navigateur récent (Chrome, Edge, Firefox, Safari récent).";
      return;
    }

    var format = FORMATS[$("format").value] || FORMATS.vertical;
    var duree = DUREES.indexOf(parseInt($("duree").value, 10)) >= 0
      ? parseInt($("duree").value, 10) : 6;
    var cfg = {
      marque: textePropre($("marque").value, 24) || "MA MARQUE",
      titre: textePropre($("titre").value, 40),
      argument: textePropre($("argument").value, 48),
      prix: textePropre($("prix").value, 16),
      c1: hexVersNombre(couleurSure($("couleur1").value, "#e9dcc0")),
      c2: hexVersNombre(couleurSure($("couleur2").value, "#1e4d3b"))
    };

    enCours = true;
    bouton.disabled = true;
    barre.hidden = false;
    barre.value = 0;
    etat.textContent = "Chargement du modèle 3D…";

    chargerScene().then(function () {
      if (!glCanvas) {
        glCanvas = document.createElement("canvas");
        glCanvas.width = 640; glCanvas.height = 640;
        glCanvas.style.width = "640px"; glCanvas.style.height = "640px";
        glCanvas.style.position = "fixed";
        glCanvas.style.left = "-9999px"; glCanvas.style.top = "0";
        document.body.appendChild(glCanvas);
        vue = window.saql(glCanvas);
      }
      apercu.width = format.w;
      apercu.height = format.h;
      apercu.hidden = false;
      poster.hidden = true;
      var ctx = apercu.getContext("2d");

      var mime = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"]
        .filter(function (m) { return MediaRecorder.isTypeSupported(m); })[0];
      if (!mime) throw new Error("format vidéo non supporté");
      var flux = apercu.captureStream(0);
      var piste = flux.getVideoTracks()[0];
      var enregistreur = new MediaRecorder(flux, {
        mimeType: mime, videoBitsPerSecond: 5000000
      });
      var morceaux = [];
      enregistreur.ondataavailable = function (e) {
        if (e.data && e.data.size) morceaux.push(e.data);
      };
      var fini = new Promise(function (resolve) {
        enregistreur.onstop = resolve;
      });

      etat.textContent = "Génération en cours sur votre appareil (" +
        duree + " s, temps réel)… ne fermez pas l'onglet.";
      enregistreur.start(250);
      var debut = performance.now();
      var dernier = debut, imagesLentes = 0;
      /* Boucle bornée à 30 i/s, chaque image poussée explicitement
         dans le flux : fiable même si requestAnimationFrame est
         ralenti par le navigateur. */
      var minuteur = setInterval(function () {
        var maintenantMs = performance.now();
        var t = (maintenantMs - debut) / 1000;
        if (maintenantMs - dernier > 120) imagesLentes++;
        dernier = maintenantMs;
        if (t >= duree) {
          clearInterval(minuteur);
          dessiner(ctx, format.w, format.h, duree, duree, cfg);
          if (piste.requestFrame) piste.requestFrame();
          enregistreur.stop();
          return;
        }
        dessiner(ctx, format.w, format.h, t, duree, cfg);
        if (piste.requestFrame) piste.requestFrame();
        barre.value = Math.round((t / duree) * 100);
      }, Math.round(1000 / FPS));

      return fini.then(function () {
        var blob = new Blob(morceaux, { type: "video/webm" });
        if (!blob.size) throw new Error("vidéo vide");
        var url = URL.createObjectURL(blob);
        var video = $("video-resultat");
        var lien = $("telecharger");
        if (lien.dataset.url) URL.revokeObjectURL(lien.dataset.url);
        lien.dataset.url = url;
        lien.href = url;
        lien.download = "video-produit-" + format.w + "x" + format.h + ".webm";
        video.src = url;
        $("resultat").hidden = false;
        $("infos-resultat").textContent =
          format.w + "×" + format.h + " · " + duree + " s · WebM · " +
          (blob.size / 1048576).toFixed(2) + " Mo — générée sur votre appareil.";
        etat.textContent = imagesLentes > duree * 4
          ? "Vidéo prête. Votre appareil a peiné : essayez 4 s pour la suivante."
          : "Vidéo prête : regardez-la puis téléchargez-la.";
        historique.push(Date.now());
      });
    }).catch(function (err) {
      etat.textContent = "La génération a échoué sur cet appareil (" +
        (err && err.message ? err.message : "erreur inconnue") +
        "). Essayez une durée plus courte ou un autre navigateur.";
    }).then(function () {
      enCours = false;
      derniereFin = Date.now();
      bouton.disabled = false;
      barre.hidden = true;
    });
  }

  bouton.addEventListener("click", generer);
})();
