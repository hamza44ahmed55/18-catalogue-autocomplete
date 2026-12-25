import { Catalogue, normalise, priceText } from "./autocomplete.js";

/* A shop's catalogue, invented for this page. No real shop, no real prices, and
   nothing leaves the tab: the tree is built here and the timing runs here. */
const PRODUCTS = [
  { name: "سكر ناعم ١ كجم", category: "بقالة", price: 4500, hits: 412 },
  { name: "سكر خشن ١ كجم", category: "بقالة", price: 4200, hits: 96 },
  { name: "أرز مصري ٥ كجم", category: "بقالة", price: 21000, hits: 318 },
  { name: "ارز بسمتي ١ كجم", category: "بقالة", price: 13500, hits: 141 },
  { name: "شاي عالي الجودة ٢٥٠ جم", category: "مشروبات", price: 7425, hits: 265 },
  { name: "قهوة تركي مطحونة", category: "مشروبات", price: 8850, hits: 204 },
  { name: "قهوة سادة", category: "مشروبات", price: 9600, hits: 88 },
  { name: "بن برازيلي محمص", category: "مشروبات", price: 15400, hits: 61 },
  { name: "زيت عافية ١ لتر", category: "بقالة", price: 9800, hits: 377 },
  { name: "زيت زيتون بكر ٥٠٠ مل", category: "بقالة", price: 24500, hits: 73 },
  { name: "لبن جهينة ١ لتر", category: "ألبان", price: 3900, hits: 502 },
  { name: "لبن بودرة ٤٠٠ جم", category: "ألبان", price: 11500, hits: 47 },
  { name: "جبنة بيضاء ٥٠٠ جم", category: "ألبان", price: 6700, hits: 233 },
  { name: "جبنة رومي ٢٥٠ جم", category: "ألبان", price: 13200, hits: 59 },
  { name: "عسل نحل ٥٠٠ جم", category: "بقالة", price: 32000, hits: 38 },
  { name: "مكرونة اسباجتي ٤٠٠ جم", category: "بقالة", price: 1450, hits: 486 },
  { name: "مكرونة قلم ٤٠٠ جم", category: "بقالة", price: 1450, hits: 121 },
  { name: "صلصة طماطم ٣٢٠ جم", category: "بقالة", price: 2200, hits: 190 },
  { name: "تونة قطع ١٨٠ جم", category: "معلبات", price: 5600, hits: 158 },
  { name: "فول مدمس ٤٠٠ جم", category: "معلبات", price: 1800, hits: 344 },
  { name: "صابون غسيل ٥ قطع", category: "منظفات", price: 3400, hits: 276 },
  { name: "مسحوق غسيل ٣ كجم", category: "منظفات", price: 18900, hits: 132 },
  { name: "سائل أطباق ١ لتر", category: "منظفات", price: 4300, hits: 205 },
  { name: "مناديل ورقية ٥٠٠", category: "منظفات", price: 2900, hits: 289 },
  { name: "شامبو ٤٠٠ مل", category: "عناية", price: 8700, hits: 118 },
  { name: "معجون أسنان ١٠٠ مل", category: "عناية", price: 3300, hits: 167 },
  { name: "بسكويت شاي ٢٠٠ جم", category: "حلويات", price: 1250, hits: 398 },
  { name: "شوكولاتة بالبندق", category: "حلويات", price: 4400, hits: 149 },
  { name: "مياه معدنية ١.٥ لتر", category: "مشروبات", price: 700, hits: 612 },
  { name: "عصير برتقال ١ لتر", category: "مشروبات", price: 3200, hits: 173 },
];

const COPY = {
  ar: {
    lang: "ar", toggle: "EN", toggleLabel: "English",
    title: "البحث في الكتالوج",
    subtitle: "اكتب أول حرفين وشوف الاقتراحات، من غير ما الصفحة تقرا الكتالوج كله كل مرة.",
    search: "دوّر على منتج", placeholder: "مثال: سكر، أو قهوة",
    walk: "الكتالوج مرتّب من الشجرة", time: "الوقت، مقاس على الجهاز ده",
    why: "ليه شجرة مش بحث في كل الصفوف",
    stats: (products, nodes, depth) => `${products} منتج · ${nodes} عقدة في الشجرة · أطول اسم ${depth} حرف`,
    lastQuery: (letters, found, us) => `آخر بحث: ${letters} حروف، ${found} نتيجة، ${us} ميكروثانية.`,
    noResults: (text) => `مفيش حاجة بتبدأ بـ «${text}».`,
    chosen: (name, price, category) => `اخترت: ${name} — ${price} — ${category}`,
    nothingChosen: "لسه ما اخترتش حاجة. جرّب تكتب «سكر» أو «قهوة».",
    sold: (n) => `${n} اتباع`,
    walkCap: "الترتيب ده جه من المشي على الشجرة بالحروف مرتّبة، مش من ترتيب الملف. عشان كده بيطلع مرتّب من غير ما نرتّب أي حاجة.",
    timeNote: "نفس البحث على كتالوج فيه ٢٠٠٠ منتج، مقاس هنا دلوقتي: من الشجرة، وبمسح لكل الصفوف.",
    thSize: "منتجات", thTree: "من الشجرة (µs)", thScan: "مسح الصفوف (µs)", thRatio: "الفرق",
    benchCap: "الميكروثانية لكل بحث. الشجرة بتدفع تمن الحروف اللي كتبتها بس، فمهما كبر الكتالوج الرقم مش بيتحرك؛ المسح بيكبر مع عدد الصفوف.",
    notes: [
      ["الحرف بيحدد الفرع", "كل عقدة حرف، وأول حرف بيقسّم الكتالوج كله. عشان كده البحث بيكلف عدد الحروف اللي كتبتها، مش عدد المنتجات."],
      ["الترتيب ببلاش", "المشي على الشجرة بالحروف مرتّبة بيطلع القائمة مرتّبة. مفيش فرز بعد كده، وده اللي بيخلي الاقتراحات جاهزة على طول."],
      ["العربي بيتكتب بأربع طرق", "أحمد و احمد و آحمد نفس الاسم. الصفحة بتوحّد الحروف قبل ما تحطها في الشجرة، فاللي بيكتب بأي طريقة بيلاقي المنتج."],
      ["الترتيب بالبيع مش بالحروف", "الشجرة بترجّع كل اللي بيبدأ بالحروف، وبعدين بنرتّبهم بالمبيعات. عندنا بنوقف عند حد أقصى للمطابقات، وده مكتوب في الكود."],
    ],
    badge: "المشروع 18 من 100",
  },
  en: {
    lang: "en", toggle: "العربية", toggleLabel: "Arabic",
    title: "Catalogue search",
    subtitle: "Type the first two letters and watch the suggestions, without reading the whole catalogue every time.",
    search: "Find a product", placeholder: "for example: سكر, or قهوة",
    walk: "The catalogue, ordered by the tree", time: "The time, measured on this device",
    why: "Why a tree, not a scan of every row",
    stats: (products, nodes, depth) => `${products} products · ${nodes} nodes in the tree · longest name ${depth} characters`,
    lastQuery: (letters, found, us) => `Last query: ${letters} letters, ${found} results, ${us} microseconds.`,
    noResults: (text) => `Nothing starts with “${text}”.`,
    chosen: (name, price, category) => `Chosen: ${name} — ${price} — ${category}`,
    nothingChosen: "Nothing chosen yet. Try typing “سكر” or “قهوة”. The catalogue is in Arabic, so the search is too.",
    sold: (n) => `${n} sold`,
    walkCap: "This order came from walking the tree with its letters sorted, not from the order of the file. That is why it comes out sorted without sorting anything.",
    timeNote: "The same search over a catalogue of 2,000 products, timed here just now: from the tree, and by scanning every row.",
    thSize: "products", thTree: "from the tree (µs)", thScan: "scan every row (µs)", thRatio: "scan/tree",
    benchCap: "Microseconds per search. The tree pays only for the letters you typed, so its number does not move as the catalogue grows; the scan grows with the number of rows.",
    notes: [
      ["The letter decides the branch", "every node is one character, and the first character splits the whole catalogue. So a search costs the letters you typed, not the products you have."],
      ["The order is free", "walking the tree with its letters in order comes out in order. Nothing is sorted afterwards, which is why the suggestions are ready as they are."],
      ["Arabic is typed four ways", "أحمد, احمد and آحمد are one name. The page folds the letters before they go into the tree, so whichever way it is typed finds the product."],
      ["Ranked by sales, not by letters", "the tree returns everything under the prefix, and the ranking by sales happens after it. There is a cap on how many matches are ranked, and the code says so."],
    ],
    badge: "Project 18 of 100",
  },
};

const $ = (id) => document.getElementById(id);
let lang = location.hash === "#en" ? "en" : "ar";
let chosen = null;
let lastQuery = null;

const catalogue = new Catalogue(PRODUCTS);
const stats = catalogue.stats();

function esc(text) {
  return String(text).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
}

function timed(operation, floorMs = 30) {
  let repeats = 8;
  for (let attempt = 0; attempt < 14; attempt += 1) {
    const started = performance.now();
    for (let round = 0; round < repeats; round += 1) operation();
    const elapsed = performance.now() - started;
    if (elapsed >= floorMs) return (elapsed / repeats) * 1000;
    repeats *= 4;
  }
  return NaN;
}

/* A bigger catalogue, generated here, so the timing means something: 2,000
   products made of a few hundred word pairs, which is a small shop. */
function bigCatalogue(count = 2000) {
  const starts = ["سكر", "قهوة", "شاي", "أرز", "زيت", "لبن", "جبنة", "عسل", "مكرونة", "صلصة",
    "تونة", "فول", "صابون", "مسحوق", "شامبو", "بسكويت", "شوكولاتة", "مياه", "عصير", "مناديل"];
  const ends = ["ناعم", "خشن", "كبير", "صغير", "فاخر", "عادي", "ممتاز", "اقتصادي", "بلدي", "مستورد"];
  const items = [];
  for (let index = 0; index < count; index += 1) {
    const start = starts[index % starts.length];
    const end = ends[Math.floor(index / starts.length) % ends.length];
    items.push({ name: `${start} ${end} ${index}`, category: "بقالة", price: 1000 + index, hits: (index * 37) % 500 });
  }
  return new Catalogue(items);
}

let bench = { products: 0, rows: [] };

function measure() {
  const big = bigCatalogue();
  const prefix = "سك";
  const treeUs = timed(() => { big.suggest(prefix, 8); }, 20);
  const key = normalise(prefix);
  const scanUs = timed(() => {
    const matches = big.products.filter((product) => normalise(product.name).startsWith(key));
    matches.sort((a, b) => b.hits - a.hits);
    matches.slice(0, 8);
  }, 20);
  bench = { products: big.size, rows: [{ size: big.size, treeUs, scanUs, ratio: treeUs ? scanUs / treeUs : 0 }] };
}

function renderSuggestions(answers, text) {
  const copy = COPY[lang];
  const list = $("suggestions");
  if (!text) {
    list.innerHTML = "";
    $("query").setAttribute("aria-expanded", "false");
    return;
  }
  if (!answers.length) {
    list.innerHTML = `<li class="empty">${esc(copy.noResults(text))}</li>`;
    $("query").setAttribute("aria-expanded", "false");
    return;
  }
  list.innerHTML = answers.map((answer, index) => {
    const product = answer.product;
    return `<li role="option" id="option-${index}" data-name="${esc(product.name)}" aria-selected="false">
      <span class="name"><bdi>${esc(product.name)}</bdi></span>
      <span class="meta"><span class="num">${priceText(product.price)}</span><span>${esc(copy.sold(product.hits))}</span></span>
    </li>`;
  }).join("");
  $("query").setAttribute("aria-expanded", "true");
}

function render() {
  const copy = COPY[lang];
  document.documentElement.lang = copy.lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = lang === "ar" ? "البحث في الكتالوج · Catalogue search" : "Catalogue search · البحث في الكتالوج";
  for (const [id, key] of [["title", "title"], ["subtitle", "subtitle"], ["search-heading", "search"],
    ["walk-heading", "walk"], ["time-heading", "time"], ["why-heading", "why"], ["badge", "badge"],
    ["walk-cap", "walkCap"], ["time-note", "timeNote"], ["bench-cap", "benchCap"],
    ["th-size", "thSize"], ["th-tree", "thTree"], ["th-scan", "thScan"], ["th-ratio", "thRatio"]]) {
    $(id).textContent = copy[key];
  }
  $("lang").textContent = copy.toggle;
  $("lang").setAttribute("aria-label", copy.toggleLabel);
  $("query").setAttribute("placeholder", copy.placeholder);
  $("query").setAttribute("aria-label", copy.search);

  $("stats").textContent = copy.stats(stats.products, stats.nodes, stats.depth);
  $("chosen").innerHTML = chosen
    ? `<b>${esc(copy.chosen(chosen.name, chosen.price, chosen.category))}</b>`
    : esc(copy.nothingChosen);

  $("walk").innerHTML = catalogue.walk().slice(0, 14).map((name) => `<li><bdi>${esc(name)}</bdi></li>`).join("");
  $("notes").innerHTML = copy.notes.map(([head, body]) => `<li><b>${esc(head)}.</b> ${esc(body)}</li>`).join("");

  renderBench();
  if (lastQuery) renderSuggestions(lastQuery.answers, lastQuery.text);
}

function renderBench() {
  const copy = COPY[lang];
  const waiting = '<tr><td class="n">…</td><td class="n">…</td><td class="n">…</td><td class="n">…</td></tr>';
  $("bench").innerHTML = bench.rows.length ? bench.rows.map((row) => `<tr>
      <td class="n">${row.size.toLocaleString("en-US")}</td>
      <td class="n">${row.treeUs.toFixed(2)}</td>
      <td class="n">${row.scanUs.toFixed(2)}</td>
      <td class="n">${row.ratio >= 100 ? Math.round(row.ratio).toLocaleString("en-US") : row.ratio.toFixed(1)}×</td>
    </tr>`).join("") : waiting;
  $("bench-cap").textContent = copy.benchCap;
}

/* -- typing ------------------------------------------------------------- */

function search() {
  const text = $("query").value;
  if (!normalise(text)) {
    lastQuery = null;
    renderSuggestions([], "");
    $("chosen").innerHTML = esc(COPY[lang].nothingChosen);
    return;
  }
  const started = performance.now();
  const answers = catalogue.suggest(text, 6);
  const us = (performance.now() - started) * 1000;
  lastQuery = { text, answers };
  renderSuggestions(answers, text);
  // A single query is often below the browser clock's resolution; "<1" is the
  // honest way to say that rather than printing 0.0.
  const shown = us < 1 ? "<1" : us.toFixed(1);
  $("chosen").innerHTML = `<span class="num">${esc(COPY[lang].lastQuery(normalise(text).length, answers.length, shown))}</span>`;
}

$("query").addEventListener("input", search);

$("query").addEventListener("keydown", (event) => {
  const items = [...$("suggestions").querySelectorAll('li[role="option"]')];
  if (!items.length) return;
  const current = items.findIndex((item) => item.getAttribute("aria-selected") === "true");
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    const next = (current + step + items.length) % items.length;
    items.forEach((item, index) => item.setAttribute("aria-selected", index === next ? "true" : "false"));
    $("query").setAttribute("aria-activedescendant", items[next].id);
    return;
  }
  if (event.key === "Enter" && current >= 0) {
    event.preventDefault();
    items[current].click();
    return;
  }
  if (event.key === "Escape") {
    renderSuggestions([], "");
    $("query").removeAttribute("aria-activedescendant");
  }
});

$("suggestions").addEventListener("click", (event) => {
  const item = event.target.closest('li[role="option"]');
  if (!item) return;
  const name = item.dataset.name;
  const product = PRODUCTS.find((entry) => entry.name === name);
  if (!product) return;
  chosen = { name: product.name, price: priceText(product.price), category: product.category };
  $("query").value = product.name;
  renderSuggestions([], "");
  $("chosen").innerHTML = `<b>${esc(COPY[lang].chosen(chosen.name, chosen.price, chosen.category))}</b>`;
});

$("lang").addEventListener("click", () => {
  lang = lang === "ar" ? "en" : "ar";
  history.replaceState(null, "", lang === "en" ? "#en" : location.pathname + location.search);
  render();
  $("lang").focus();
});

render();
requestAnimationFrame(() => {
  measure();
  renderBench();
});
