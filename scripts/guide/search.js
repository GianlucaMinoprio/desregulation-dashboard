function rankChanges(query, entries, tags, examples) {
  if (!query.trim()) return entries.slice();
  const words = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/([a-z])-(?=[a-z])/g, '$1').match(/[a-z0-9]+/g) || [];
  const ignore = new Set(words(`de del la las el lo los un una unos unas al con en para por y o a sin que se
    mi mis tu tus me te nos yo es son hay tengo como donde cuando cuanto cual puedo podés quiero
    necesito busco hago estoy soy voy vamos olvide olvidaste perdi`));
  // Use the index language, including when retrying a query after a switch.
  if (entries[0]?.keywords) {
    for (const word of words(`the an a i we can do does did how what where when are is was my our to for
      in on at by with and or of without from get have need want about you your forgot lost`)) ignore.add(word);
  }
  const terms = [...new Set(words(query).filter(word => !ignore.has(word)))];
  if (!terms.length) return [];

  // Local vocabulary belongs to a topic, not every occurrence of a word in the guide.
  const aliases = {
    'permiso-de-viaje': 'viajo viajamos bebe bebes hijo hija hijas chico chica chicas nene nena nenes nenas niño niña niñas menores hijos chicos permiso pasaporte',
    'pagar-sin-sube': 'pago pagos paga pagas abonar colectivo colectivos bondi bondis boleto sube suve tarjeta',
    alquileres: 'alquilo alquilando alquilas alquile alquiler alquilar inquilino inquilina inquilinas inquilinos depto departamento dueño dueña contrato aumento ajuste renovar renovacion',
    medicamentos: 'medicina medicinas remedio remedios medicamento medicamentos farmacia farmacias',
    'receta-digital': 'receta recetas doctor doctora medico medica medicos medicas electronica electronicas prescripcion',
    'registro-automotor': 'auto autos coche coches automovil automoviles vehiculo vehiculos papeles registro automotor tramite',
    micros: 'viajar viajo micro micros omnibus',
  };
  const topics = new Map(examples.map(([id, name]) => [id, name]));
  const vocabulary = new Set();
  const documents = entries.map(entry => {
    const index = new Map();
    function add(weight, ...fields) {
      for (const word of words(fields.join(' '))) {
        index.set(word, weight);
        vocabulary.add(word);
      }
    }
    add(1, entry.antes, entry.ahora, entry.personas, entry.norma, entry.beneficio, entry.resumen);
    add(3, entry.categoria, tags[entry.id]);
    add(4, aliases[entry.slug], entry.keywords);
    add(5, entry.titulo, entry.question, topics.get(entry.id));
    return {entry, index};
  });

  // A single insertion, deletion, substitution or adjacent transposition.
  function typo(a, b) {
    if (Math.abs(a.length - b.length) > 1 || b.length < 4) return false;
    if (a.length > b.length) [a, b] = [b, a];
    let i = 0;
    while (i < a.length && a[i] === b[i]) i++;
    if (a.length !== b.length) return a.slice(i) === b.slice(i + 1);
    return (i > 0 && a.length >= 5 && a.slice(i + 1) === b.slice(i + 1)) ||
      (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
  }

  // Never expand a known term (e.g. auto → autorización). Only correct topic words.
  const unknown = terms.filter(term => !vocabulary.has(term));
  if (unknown.some(term => term.length < 4 || !/^[a-z]+$/.test(term))) return [];
  function score(index) {
    let total = 0;
    for (const term of terms) {
      let best = index.get(term) || 0;
      if (unknown.includes(term)) {
        for (const [word, weight] of index) {
          if (weight < 3 || ignore.has(word)) continue;
          if (word.startsWith(term) || typo(term, word)) best = Math.max(best, weight);
        }
      }
      if (!best) return 0;
      total += best;
    }
    return total;
  }
  return documents.map(({entry, index}) => ({entry, score: score(index)}))
    .filter(hit => hit.score).sort((a, b) => b.score - a.score).map(hit => hit.entry);
}