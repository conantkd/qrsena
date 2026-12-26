"""Texts of the guide on asking for Google reviews, in Spanish and English."""

from __future__ import annotations

PATHS = {"es": "/como-pedir-resenas-google/", "en": "/en/how-to-ask-for-google-reviews/"}

GUIDE: dict[str, dict[str, str]] = {
    "es": {
        "html_lang": "es",
        "og_locale": "es_ES",
        "home": "/",
        "other_label": "English",
        "title": "Cómo pedir reseñas en Google: cuándo, qué decir y ejemplos · QRseña",
        "description": "Guía corta para pedir reseñas en Google sin incomodar: dónde está tu enlace, el mejor momento según tu negocio, mensajes para copiar y lo que Google prohíbe.",
        "h1": "Cómo pedir reseñas en Google sin incomodar a tus clientes",
        "lead": "Pídelas a todos, justo después de una buena atención, y dales un enlace que abra directo.",
        "body": """
  <h2>1. Consigue tu enlace</h2>
  <p>Hazlo desde un computador, con la cuenta de Google que administra tu negocio:</p>
  <ol>
    <li>Busca tu negocio en Google y abre tu perfil.</li>
    <li>Entra en <b>Leer opiniones → Obtener más opiniones</b>. En España dice <b>Leer reseñas → Consigue más reseñas</b>.</li>
    <li>Copia el enlace. Si tienes varias sedes, cada una tiene el suyo.</li>
  </ol>

  <h2>2. Elige el momento</h2>
  <dl>
    <div><dt>Restaurante o café</dt><dd>Al llevar la cuenta.</dd></div>
    <div><dt>Peluquería o estética</dt><dd>Cuando la persona se mira al espejo.</dd></div>
    <div><dt>Taller o reparaciones</dt><dd>Al entregar el trabajo y explicar lo que hiciste.</dd></div>
    <div><dt>Tienda</dt><dd>En la bolsa o en la factura.</dd></div>
    <div><dt>Servicio a domicilio</dt><dd>Por WhatsApp, el mismo día.</dd></div>
  </dl>

  <h2>3. Dilo fácil</h2>
  <div class="say"><b>En persona</b>«Gracias por venir. Si quieres contar cómo te fue, con este código llegas directo a Google.»</div>
  <div class="say"><b>Por WhatsApp</b>«Hola, [nombre]. Gracias por elegirnos hoy. ¿Nos cuentas en Google cómo te fue? Nos ayuda a mejorar: [enlace]»</div>
  <div class="say"><b>En la factura</b>«¿Cómo te fue hoy? Escanea y cuéntanos en Google.»</div>
  <p class="note">Para dejar la reseña, la persona necesita una cuenta de Google.</p>

  <h2>4. Pon el QR donde haya una pausa</h2>
  <p>La mesa, la caja o la sala de espera funcionan mejor que la puerta, donde nadie se detiene. Antes de imprimir muchas copias, prueba una con tu celular, a la distancia y con la luz reales.</p>

  <h2>5. Lo que Google no permite</h2>
  <ul>
    <li>Dar descuentos, regalos o dinero a cambio de una reseña.</li>
    <li>Pedirla solo a quienes quedaron contentos, o frenar las negativas.</li>
    <li>Presionar para que la escriban ahí mismo, en tu local.</li>
    <li>Exigir a tu equipo un número de reseñas o que los mencionen por su nombre.</li>
  </ul>
  <p class="note">Fuente: <a href="https://support.google.com/contributionpolicy/answer/7400114?hl=es-419" rel="noopener">políticas de contenido de Google</a>.</p>

  <h2>6. Responde, sobre todo a las malas</h2>
  <div class="say"><b>A una buena</b>«Gracias, [nombre]. Nos alegra que te gustara [detalle]. Te esperamos.»</div>
  <div class="say"><b>A una mala</b>«Lamentamos lo que pasó, [nombre]. Queremos solucionarlo: escríbenos a [contacto]. — [tu nombre]»</div>
  <p>Sé breve, no discutas y nunca publiques datos del cliente.</p>
""",
        "cta_title": "Haz tu volante con QR",
        "cta_text": "Con tu logo y tus colores, listo para imprimir. Gratis y sin registro.",
        "cta_button": "Crear mi volante",
        "footer_left": "No afiliado a Google",
        "footer_right": '<a href="https://arepabytes.tech/">Hecho por ArepaBytes</a>',
    },
    "en": {
        "html_lang": "en",
        "og_locale": "en_US",
        "home": "/en/",
        "other_label": "Español",
        "title": "How to ask for Google reviews: timing, wording and examples · QRseña",
        "description": "A short guide to asking for Google reviews without being pushy: where your link is, the best moment for your business, messages to copy and what Google forbids.",
        "h1": "How to ask for Google reviews without being pushy",
        "lead": "Ask everyone, right after good service, and give them a link that opens straight away.",
        "body": """
  <h2>1. Get your link</h2>
  <p>Use a computer, signed in to the Google account that manages your business:</p>
  <ol>
    <li>Search for your business on Google and open your profile.</li>
    <li>Go to <b>Read reviews → Get more reviews</b>.</li>
    <li>Copy the link. If you have several locations, each one has its own.</li>
  </ol>

  <h2>2. Pick the moment</h2>
  <dl>
    <div><dt>Restaurant or café</dt><dd>When you bring the bill.</dd></div>
    <div><dt>Hair or beauty salon</dt><dd>When they look in the mirror.</dd></div>
    <div><dt>Repairs</dt><dd>When you hand over the work and explain what you did.</dd></div>
    <div><dt>Shop</dt><dd>In the bag or on the receipt.</dd></div>
    <div><dt>Home services</dt><dd>By text message, the same day.</dd></div>
  </dl>

  <h2>3. Keep the words simple</h2>
  <div class="say"><b>In person</b>“Thanks for coming in. If you'd like to share how it went, this code takes you straight to Google.”</div>
  <div class="say"><b>By message</b>“Hi [name], thanks for choosing us today. Would you tell us on Google how it went? It helps us improve: [link]”</div>
  <div class="say"><b>On the receipt</b>“How did we do today? Scan and tell us on Google.”</div>
  <p class="note">People need a Google account to leave a review.</p>

  <h2>4. Put the QR code where people pause</h2>
  <p>Tables, the counter or the waiting area work better than the door, where nobody stops. Before printing many copies, test one with your phone at the real distance and in the real light.</p>

  <h2>5. What Google doesn't allow</h2>
  <ul>
    <li>Giving discounts, gifts or money in exchange for a review.</li>
    <li>Asking only happy customers, or discouraging negative reviews.</li>
    <li>Pressuring people to write it while they are at your business.</li>
    <li>Setting your staff a number of reviews to collect, or asking for reviews that name them.</li>
  </ul>
  <p class="note">Source: <a href="https://support.google.com/contributionpolicy/answer/7400114?hl=en" rel="noopener">Google's content policies</a>.</p>

  <h2>6. Reply, above all to the bad ones</h2>
  <div class="say"><b>To a good one</b>“Thank you, [name]. We're glad you liked [detail]. See you soon.”</div>
  <div class="say"><b>To a bad one</b>“We're sorry this happened, [name]. We want to put it right: please write to [contact]. — [your name]”</div>
  <p>Be brief, don't argue and never post the customer's details.</p>
""",
        "cta_title": "Make your QR flyer",
        "cta_text": "With your logo and colors, ready to print. Free, no sign-up.",
        "cta_button": "Create my flyer",
        "footer_left": "Not affiliated with Google",
        "footer_right": '<a href="https://arepabytes.tech/">Made by ArepaBytes</a>',
    },
}
