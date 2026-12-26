"""Texts of the web app in Spanish and English: the page, its script and the API errors."""

from __future__ import annotations

LANGUAGES = ("es", "en")
CONTACT_EMAIL = "info@arepabytes.tech"

PAGE: dict[str, dict[str, str]] = {
    "es": {
        "html_lang": "es",
        "og_locale": "es_ES",
        "path": "/",
        "other_path": "/en/",
        "other_label": "English",
        "title": "QRseña · Generador gratis de QR y volantes para pedir reseñas en Google",
        "description": "Crea gratis códigos QR con tu logo y volantes listos para imprimir que invitan a tus clientes a dejar una reseña en Google. Varias sedes, tus colores, PDF A4 y A5. Open source.",
        "og_title": "QRseña · QR y volantes para pedir reseñas en Google",
        "og_description": "QR con tu logo y volantes listos para imprimir, gratis y open source.",
        "nav_how": "Cómo funciona",
        "nav_guide": "Guía",
        "guide_path": "/como-pedir-resenas-google/",
        "guide_title": "Guía: cómo pedir reseñas",
        "nav_faq": "Preguntas",
        "hero_title": "Consigue más <em>reseñas en Google</em> con un QR que tus clientes sí escanean",
        "hero_text": "Crea códigos QR con tu logo y volantes listos para imprimir, con tus colores y para todas tus sedes. Gratis, sin registro y open source.",
        "badge_1": "✓ Sin registro",
        "badge_2": "✓ PDF A4 y A5 para imprenta",
        "badge_3": "✓ Comprobamos que cada QR escanee",
        "badge_4": "✓ Tus archivos se borran en 10 min",
        "step_business": "1 · Tu negocio",
        "brand_label": "Nombre del negocio",
        "brand_default": "Café La Arepa",
        "logo_label": "Logo (PNG, JPG o WEBP, máx. 5 MB; se recorta en círculo)",
        "flyer_language": "Idioma del volante",
        "font": "Fuente",
        "step_locations": "2 · Sedes",
        "add_location": "+ Añadir sede",
        "locations_hint": 'Pega el enlace de reseñas de tu perfil de Google (g.page/r/…/review) o un Place ID. <a href="#enlace">¿Dónde lo encuentro?</a>',
        "step_texts": "3 · Diseño",
        "texts_label": "Personalizar textos",
        "steps_label": "Pasos",
        "menu": "Menú",
        "close": "Cerrar",
        "devs_short": "Para desarrolladores",
        "made_by": "Hecho por ArepaBytes",
        "not_affiliated": "No afiliado a Google",
        "palette_label": "Paleta",
        "custom_label": "Ajustar cada color",
        "title_label": "Título",
        "title_placeholder": "¡DÉJANOS TU OPINIÓN!",
        "subtitle_label": "Subtítulo",
        "subtitle_placeholder": "¿Cómo fue tu experiencia hoy?",
        "build": "Generar mi kit para imprimir",
        "policy_hint": "Google prohíbe ofrecer premios a cambio de reseñas o pedirlas solo a clientes satisfechos.",
        "preview_empty": "La vista previa aparecerá aquí.",
        "how_title": "Cómo funciona",
        "step1": "<b>Paso 1</b>Copia el enlace para pedir reseñas desde tu Perfil de Empresa de Google.",
        "step2": "<b>Paso 2</b>Sube tu logo, elige tus colores y añade una fila por cada sede.",
        "step3": "<b>Paso 3</b>Descarga los PDF (A4 con 2 volantes por hoja o A5 con sangrado para imprenta) y el QR en PNG o SVG.",
        "step4": "<b>Paso 4</b>Imprímelos y colócalos donde el cliente termina su visita: caja, mesas, bolsas, factura.",
        "faq_title": "Preguntas frecuentes",
        "faq": """
<details id="enlace"><summary>¿Dónde encuentro el enlace para pedir reseñas?</summary>
<p>Desde un computador, busca tu negocio en Google, abre tu perfil y entra en "Leer opiniones" y luego "Obtener más opiniones" (en España, "Leer reseñas" y "Consigue más reseñas"). Copia el enlace que aparece (empieza por g.page/r/). También puedes usar el Place ID de tu negocio.</p></details>
<details><summary>¿Es gratis de verdad?</summary>
<p>Sí. QRseña es software libre con licencia MIT. Puedes usarlo aquí, instalarlo en tu computador o integrarlo en tus propias herramientas.</p></details>
<details><summary>¿Guardan mi logo o mis datos?</summary>
<p>No. La vista previa se genera en memoria y los archivos del kit se borran automáticamente a los 10 minutos. No hay cuentas ni base de datos.</p></details>
<details><summary>¿Por qué solo acepta enlaces de Google?</summary>
<p>Para que nadie use esta web para crear volantes con QR que lleven a páginas fraudulentas. Si necesitas un QR hacia otra dirección, instala QRseña en tu computador: ahí no hay esa restricción.</p></details>
<details><summary>¿Por qué comprueban que el QR escanee?</summary>
<p>Un QR con logo y degradado puede volverse ilegible si los colores tienen poco contraste. Antes de entregarte el kit decodificamos cada QR, también a tamaño pequeño, y te avisamos si hay un problema.</p></details>
<details><summary>¿Puedo ofrecer un descuento a cambio de la reseña?</summary>
<p>No. Las políticas de Google prohíben incentivar reseñas o pedirlas solo a clientes contentos, y puede costarte la eliminación de reseñas. Pide la opinión a todos por igual.</p></details>
<details><summary>¿Tiene algo que ver con Google?</summary>
<p>No. QRseña es un proyecto independiente y no está afiliado, patrocinado ni respaldado por Google. "Google" es una marca de Google LLC.</p></details>""",
        "terms_title": "Términos de uso y privacidad",
        "terms": """
<p>Usa QRseña solo con logos y nombres que te pertenezcan o que tengas permiso para usar, y nunca para contenido ilegal, ofensivo o engañoso. Los QR solo pueden apuntar a Google.</p>
<p>No guardamos tus imágenes: la vista previa se crea en memoria y los kits se borran a los 10 minutos. Para prevenir abusos registramos la dirección IP y la hora de cada visita durante unos días. No usamos cookies.</p>
<p>El servicio se ofrece tal cual, sin garantías. Para reportar un abuso o hacer una consulta escribe a <a href="mailto:{email}">{email}</a>.</p>""",
        "devs": '<b>¿Eres desarrollador o usas agentes de IA?</b><br>Instálalo con <code>uvx qrsena ui</code>, conéctalo a Claude u otro agente como servidor MCP (<code>uvx qrsena mcp</code>) o usa la librería de Python. Código en <a href="https://github.com/conantkd/qrsena" target="_blank" rel="noopener">GitHub</a>.',
        "footer_left": "QRseña v{version} · Open source (MIT) · No afiliado a Google · <a href=\"#terminos\">Términos</a>",
        "footer_right": '¿Necesitas una web o una herramienta a medida para tu negocio? <a href="https://arepabytes.tech/" target="_blank" rel="noopener">Hecho por ArepaBytes</a>',
    },
    "en": {
        "html_lang": "en",
        "og_locale": "en_US",
        "path": "/en/",
        "other_path": "/",
        "other_label": "Español",
        "title": "QRseña · Free Google review QR code and flyer generator",
        "description": "Create free QR codes with your logo and print-ready flyers that invite customers to leave a Google review. Multiple locations, your colors, A4 and A5 PDFs. Open source.",
        "og_title": "QRseña · QR codes and flyers that ask for Google reviews",
        "og_description": "QR codes with your logo and print-ready flyers, free and open source.",
        "nav_how": "How it works",
        "nav_guide": "Guide",
        "guide_path": "/en/how-to-ask-for-google-reviews/",
        "guide_title": "Guide: how to ask for reviews",
        "nav_faq": "FAQ",
        "hero_title": "Get more <em>Google reviews</em> with a QR code your customers actually scan",
        "hero_text": "Create QR codes with your logo and print-ready flyers in your colors, for every location you have. Free, no sign-up, open source.",
        "badge_1": "✓ No sign-up",
        "badge_2": "✓ A4 and A5 print-ready PDFs",
        "badge_3": "✓ Every QR is checked to scan",
        "badge_4": "✓ Files deleted after 10 min",
        "step_business": "1 · Your business",
        "brand_label": "Business name",
        "brand_default": "Arepa Café",
        "logo_label": "Logo (PNG, JPG or WEBP, max 5 MB; cropped to a circle)",
        "flyer_language": "Flyer language",
        "font": "Font",
        "step_locations": "2 · Locations",
        "add_location": "+ Add location",
        "locations_hint": 'Paste the review link from your Google Business Profile (g.page/r/…/review) or a Place ID. <a href="#enlace">Where do I find it?</a>',
        "step_texts": "3 · Design",
        "texts_label": "Customize text",
        "steps_label": "Steps",
        "menu": "Menu",
        "close": "Close",
        "devs_short": "For developers",
        "made_by": "Made by ArepaBytes",
        "not_affiliated": "Not affiliated with Google",
        "palette_label": "Palette",
        "custom_label": "Fine-tune each color",
        "title_label": "Title",
        "title_placeholder": "LEAVE US A REVIEW!",
        "subtitle_label": "Subtitle",
        "subtitle_placeholder": "How was your visit today?",
        "build": "Build my print kit",
        "policy_hint": "Google forbids offering rewards for reviews or asking only happy customers.",
        "preview_empty": "The preview will appear here.",
        "how_title": "How it works",
        "step1": "<b>Step 1</b>Copy the review link from your Google Business Profile.",
        "step2": "<b>Step 2</b>Upload your logo, pick your colors and add one row per location.",
        "step3": "<b>Step 3</b>Download the PDFs (A4 with 2 flyers per sheet, or A5 with bleed for print shops) and the QR code as PNG or SVG.",
        "step4": "<b>Step 4</b>Print them and place them where the visit ends: the counter, tables, bags, receipts.",
        "faq_title": "Frequently asked questions",
        "faq": """
<details id="enlace"><summary>Where do I find the review link?</summary>
<p>On a computer, search for your business on Google, open your Business Profile and choose "Read reviews", then "Get more reviews". Copy the link it shows (it starts with g.page/r/). Your business's Place ID works too.</p></details>
<details><summary>Is it really free?</summary>
<p>Yes. QRseña is free software under the MIT license. Use it here, install it on your computer or build it into your own tools.</p></details>
<details><summary>Do you keep my logo or my data?</summary>
<p>No. The preview is made in memory and kit files are deleted automatically after 10 minutes. There are no accounts and no database.</p></details>
<details><summary>Why does it only accept Google links?</summary>
<p>So nobody can use this site to make flyers whose QR codes lead to scam pages. If you need a QR code for another address, install QRseña on your computer, where there is no such restriction.</p></details>
<details><summary>Why do you check that the QR code scans?</summary>
<p>A QR code with a logo and a gradient can become unreadable when the colors lack contrast. Before handing you the kit we decode every QR code, also at a small size, and warn you if something is wrong.</p></details>
<details><summary>Can I offer a discount in exchange for a review?</summary>
<p>No. Google's policies forbid incentivizing reviews or asking only happy customers, and breaking them can get reviews removed. Ask everyone the same way.</p></details>
<details><summary>Is this related to Google?</summary>
<p>No. QRseña is an independent project, not affiliated with, sponsored or endorsed by Google. "Google" is a trademark of Google LLC.</p></details>""",
        "terms_title": "Terms of use and privacy",
        "terms": """
<p>Only use QRseña with logos and names you own or have permission to use, and never for illegal, offensive or misleading content. QR codes can only point to Google.</p>
<p>We don't keep your images: previews are made in memory and kits are deleted after 10 minutes. To prevent abuse we log the IP address and time of each visit for a few days. We don't use cookies.</p>
<p>The service is provided as is, without warranty. To report abuse or ask a question, write to <a href="mailto:{email}">{email}</a>.</p>""",
        "devs": '<b>Developer, or using AI agents?</b><br>Install it with <code>uvx qrsena ui</code>, connect it to Claude or another agent as an MCP server (<code>uvx qrsena mcp</code>), or use the Python library. Code on <a href="https://github.com/conantkd/qrsena" target="_blank" rel="noopener">GitHub</a>.',
        "footer_left": "QRseña v{version} · Open source (MIT) · Not affiliated with Google · <a href=\"#terminos\">Terms</a>",
        "footer_right": 'Need a website or a custom tool for your business? <a href="https://arepabytes.tech/" target="_blank" rel="noopener">Made by ArepaBytes</a>',
    },
}

# Strings the page script needs at run time.
SCRIPT: dict[str, dict[str, object]] = {
    "es": {
        "colors": ["QR centro", "QR borde", "Acento", "Texto", "Texto suave", "Fondo", "Estrellas"],
        "labels": {"a4": "PDF A4 (2 por hoja)", "a5": "PDF A5 (imprenta)", "png": "QR PNG", "svg": "QR SVG"},
        "locations": [["Sede Centro", "https://g.page/r/EXAMPLE-CENTRO/review"], ["Sede Norte", "https://g.page/r/EXAMPLE-NORTE/review"]],
        "loc_name": "Sede Norte",
        "loc_name_label": "Nombre de la sede",
        "loc_link_label": "Enlace de reseñas",
        "remove": "Quitar sede",
        "need_brand": "Escribe el nombre del negocio y al menos una sede con su enlace.",
        "incomplete": "Datos incompletos.",
        "error": "Error",
        "scan_ok": "✓ Este QR escanea correctamente.",
        "kit_ok": "✓ Kit listo. Todos los QR escanean correctamente.",
        "expires": "Los enlaces caducan en {n} minutos.",
        "zip": "⬇ Descargar todo (.zip)",
        "generating": "Generando tu kit…",
        "preview_alt": "Vista previa del volante",
        "updating": "Actualizando…",
        "preset_names": {"logo": "🎨 De tu logo", "cafe": "Café", "forest": "Bosque", "ocean": "Océano", "wine": "Vino", "charcoal": "Carbón"},
        "palette_from_logo": "Colores tomados de tu logo. Puedes ajustarlos abajo.",
        "palette_need_logo": "Sube un logo para sacar sus colores.",
        "palette_custom": "Personalizada",
        "next": "Siguiente",
        "back": "Atrás",
        "wizard_steps": ["Tu negocio", "Sedes", "Diseño"],
        "build_short": "Generar kit",
        "need_brand_only": "Escribe el nombre de tu negocio.",
        "need_location": "Añade al menos una sede con su enlace de reseñas.",
        "files_more": "Archivos sueltos",
        "skip": "Ver todo en una página",
        "back_to_steps": "Volver al paso a paso",
        "step_title": "Paso {n} de 3 · {name}",
    },
    "en": {
        "colors": ["QR center", "QR edge", "Accent", "Text", "Soft text", "Background", "Stars"],
        "labels": {"a4": "A4 PDF (2 per sheet)", "a5": "A5 PDF (print shop)", "png": "QR PNG", "svg": "QR SVG"},
        "locations": [["Downtown", "https://g.page/r/EXAMPLE-DOWNTOWN/review"], ["Uptown", "https://g.page/r/EXAMPLE-UPTOWN/review"]],
        "loc_name": "Uptown",
        "loc_name_label": "Location name",
        "loc_link_label": "Review link",
        "remove": "Remove location",
        "need_brand": "Enter the business name and at least one location with its link.",
        "incomplete": "Some details are missing.",
        "error": "Error",
        "scan_ok": "✓ This QR code scans correctly.",
        "kit_ok": "✓ Kit ready. Every QR code scans correctly.",
        "expires": "Links expire in {n} minutes.",
        "zip": "⬇ Download everything (.zip)",
        "generating": "Building your kit…",
        "preview_alt": "Flyer preview",
        "updating": "Updating…",
        "preset_names": {"logo": "🎨 From your logo", "cafe": "Café", "forest": "Forest", "ocean": "Ocean", "wine": "Wine", "charcoal": "Charcoal"},
        "palette_from_logo": "Colors taken from your logo. Fine-tune them below.",
        "palette_need_logo": "Upload a logo to use its colors.",
        "palette_custom": "Custom",
        "next": "Next",
        "back": "Back",
        "wizard_steps": ["Your business", "Locations", "Design"],
        "build_short": "Build kit",
        "need_brand_only": "Enter your business name.",
        "need_location": "Add at least one location with its review link.",
        "files_more": "Individual files",
        "skip": "See everything on one page",
        "back_to_steps": "Back to step by step",
        "step_title": "Step {n} of 3 · {name}",
    },
}

ERRORS: dict[str, dict[str, str]] = {
    "es": {
        "rate_limited": "Demasiadas solicitudes. Espera un minuto e inténtalo de nuevo.",
        "busy": "El servidor está ocupado. Inténtalo en unos segundos.",
        "expired": "Este kit ya expiró. Genéralo de nuevo.",
        "config_too_big": "La configuración es demasiado grande.",
        "config_invalid": "Configuración inválida.",
        "max_locations": "Máximo {n} sedes por kit.",
        "logo_too_big": "El logo pesa más de {n} MB.",
        "logo_format": "El logo debe ser PNG, JPG o WEBP.",
        "logo_pixels": "El logo tiene demasiados píxeles. Usa una imagen más pequeña.",
        "logo_unreadable": "No se pudo leer el logo. Prueba con otro archivo PNG o JPG.",
        "not_google": "{name}: en esta web el QR solo puede llevar a Google (enlace g.page, Google Maps o Place ID).",
    },
    "en": {
        "rate_limited": "Too many requests. Wait a minute and try again.",
        "busy": "The server is busy. Try again in a few seconds.",
        "expired": "This kit has expired. Build it again.",
        "config_too_big": "The settings are too large.",
        "config_invalid": "Invalid settings.",
        "max_locations": "At most {n} locations per kit.",
        "logo_too_big": "The logo is larger than {n} MB.",
        "logo_format": "The logo must be PNG, JPG or WEBP.",
        "logo_pixels": "The logo has too many pixels. Use a smaller image.",
        "logo_unreadable": "The logo could not be read. Try another PNG or JPG file.",
        "not_google": "{name}: on this site the QR code can only lead to Google (a g.page link, Google Maps or a Place ID).",
    },
}


def pick(lang: str | None) -> str:
    return lang if lang in LANGUAGES else "es"


def error(lang: str | None, key: str, **values: object) -> str:
    return ERRORS[pick(lang)][key].format(**values)
