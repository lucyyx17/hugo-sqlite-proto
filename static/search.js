// static/search.js — búsqueda en el navegador con JavaScript sencillo, sin dependencias.
// Arriba van las funciones puras (solo dependen de sus parámetros y no tocan el DOM).
// Abajo va la parte que interactúa con la página (DOM).

// --- funciones puras --------------------------------------------------------

// Pasa un texto a minúsculas y quita tildes para comparar sin que importen acentos.
const normalize = (texto) => {
  return texto.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
};

// Separa la búsqueda del usuario en palabras sueltas y descarta espacios vacíos.
const terms = (consulta) => {
  const limpia = normalize(consulta);
  return limpia.split(/\s+/).filter((palabra) => palabra.length > 0);
};

// Junta en un solo texto normalizado el título, las etiquetas y el contenido del post.
const haystack = (post) => {
  const etiquetas = Array.isArray(post.tags) ? post.tags.join(" ") : "";
  return normalize(`${post.title} ${etiquetas} ${post.text}`);
};

// Comprueba si un post contiene todos los términos buscados.
const matches = (listaTerminos) => (post) => {
  const textoPost = haystack(post);
  return listaTerminos.every((termino) => textoPost.includes(termino));
};

// Cuenta cuántas veces aparece un término concreto dentro de un texto ya normalizado.
const countOccurrences = (texto, termino) => {
  if (!texto || !termino) return 0;

  let veces = 0;
  let inicio = 0;

  // Busca el término a partir de "inicio" y avanza para seguir contando.
  while (true) {
    const posicion = texto.indexOf(termino, inicio);
    if (posicion === -1) break;
    veces += 1;
    inicio = posicion + termino.length;
  }

  return veces;
};

// Calcula la puntuación total de un post sumando las apariciones de cada término.
const scorePost = (listaTerminos, post) => {
  const textoPost = haystack(post);
  let puntos = 0;

  for (const termino of listaTerminos) {
    puntos += countOccurrences(textoPost, termino);
  }

  return puntos;
};

// Filtra los posts que coinciden y los ordena de mayor a menor número de coincidencias
// sin modificar el array original "posts".
const search = (posts, consulta) => {
  const listaTerminos = terms(consulta);
  if (listaTerminos.length === 0) return [];

  const filtrados = posts.filter(matches(listaTerminos));

  // Creamos una copia con [...filtrados] para no mutar el array original al ordenar.
  return [...filtrados].sort((a, b) => {
    const puntosA = scorePost(listaTerminos, a);
    const puntosB = scorePost(listaTerminos, b);
    return puntosB - puntosA;
  });
};

// --- efectos (DOM) ----------------------------------------------------------

// Crea un elemento <li> con el enlace y los datos básicos de un post.
const toItem = (base) => (post) => {
  const enlace = document.createElement("a");
  enlace.href = base.replace(/\/$/, "") + post.url;
  enlace.textContent = post.title;

  const meta = document.createElement("span");
  meta.className = "meta";
  meta.textContent = ` ${post.date.slice(0, 10)} — ${post.summary}`;

  const li = document.createElement("li");
  li.append(enlace, meta);
  return li;
};

// Crea el mensaje que se muestra cuando la búsqueda no devuelve resultados.
const emptyItem = () => {
  const li = document.createElement("li");
  li.className = "meta";
  li.textContent = "Sin resultados.";
  return li;
};

// Carga el índice JSON y escucha lo que escribe el usuario en el buscador.
const main = async () => {
  const input = document.querySelector("#q");
  const list = document.querySelector("#results");
  if (!input || !list) return;

  const { index, base } = list.dataset;
  const respuesta = await fetch(index);
  const posts = await respuesta.json();

  input.addEventListener("input", () => {
    const encontrados = search(posts, input.value);
    const elementos = encontrados.map(toItem(base));
    const tieneTexto = input.value.trim().length > 0;

    if (elementos.length > 0 || !tieneTexto) {
      list.replaceChildren(...elementos);
    } else {
      list.replaceChildren(emptyItem());
    }
  });
};

main().catch((err) => console.error("search.js:", err));
