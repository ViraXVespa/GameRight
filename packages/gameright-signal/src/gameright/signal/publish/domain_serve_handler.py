from __future__ import annotations
import base64
import gzip
import hashlib
import hmac
import json
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .. import privacy
from ..githubadapter import AdapterConfig
from ..page import PAGE_HTML
from gameright.core.surfacecredential import SURFACE_HEADER, VERIFIER_HEADER
from ..surfaceauth import SurfaceRegistry
from ..surfaceauth.registry import SurfaceRows
from .domain_serve import DomainServe
from .receipts import ReceiptLatch, ViewerWindow
from .domain_handler_reads import DomainHandlerReads
from .domain_handler_writes import DomainHandlerWrites
from .domain_handler_delivery import DomainHandlerDelivery
from .domain_handler_declare import DomainHandlerDeclare
from .domain_handler_bundle import DomainHandlerBundle
from .domain_handler_owner import DomainHandlerOwner
from ..ownerauth import OwnerGate


class DomainHandlerServe:
    def __init__(self, domain: DomainServe, surfaces: SurfaceRegistry, webhook_secret: str,
                            config: AdapterConfig | None = None,
                            view_scope: tuple[str, ...] | None = None,
                            privacy_marks=None):
        self.domain = domain; self.surfaces = surfaces; self.webhook_secret = webhook_secret; self.config = config; self.view_scope = view_scope; self.privacy_marks = privacy_marks
        """The domain serve's handler (GR #1769; the separate
        composition is GR #1813's cure): the domain routes
        alone, over a :class:`DomainServe`. No journal stands
        in this factory's closure and no route in it reaches
        one — the feed and tail routes answer with the
        retirement named, as a signpost, not a store. The
        privacy censorship stands: a marked repo's content
        strings never leave this process."""
        self.config = self.config or AdapterConfig()
        self.view_scope = tuple(self.view_scope) if self.view_scope else None

        self.viewers = ViewerWindow()
        self.refusals = ReceiptLatch()
        # The owner gate (GR #2338): the owner's own
        # login, verified against the one App through
        # the same registry the surfaces verify
        # against; its sessions stand in this process.
        self.owner_gate = OwnerGate(surfaces)



    def current_marks(self) -> privacy.PrivacyMarks:
        if self.privacy_marks is None:
            return privacy.EMPTY_MARKS
        return self.privacy_marks()


def make_domain_handler(domain: DomainServe, surfaces: SurfaceRegistry, webhook_secret: str,
                        config: AdapterConfig | None = None,
                        view_scope: tuple[str, ...] | None = None,
                        privacy_marks=None):
    serve = DomainHandlerServe(domain, surfaces, webhook_secret, config, view_scope, privacy_marks)
    return type("Handler", (DomainHandler,), {"_serve": serve})


def serve_domain(dsn: str, app_file: str, webhook_secret: str, host: str, port: int,
                 config: AdapterConfig | None = None,
                 view_scope: tuple[str, ...] | None = None,
                 privacy_marks_path: str | None = None) -> None:
    """The domain serve (GR #1769; the separate composition
    is GR #1813's cure): a :class:`DomainServe` on the
    deployment's Postgres database, the presentation
    refresher standing in its process, and the domain
    handler. No journal is opened here — the old system
    does not stand in this process in any form: no event
    store, no projection, no pumps over a retired store,
    and no watch that could end this serve on a retired
    store's word. The journal serve that once stood as the
    other composition is retired (GR #2024): the serve
    supports domain deployments only, the choice is the
    deployment's declaration, made at the command
    surface, and this process contains no road back."""
    domain = DomainServe(dsn)
    surfaces = SurfaceRegistry(SurfaceRows(domain._connect), app_file)
    # The privacy marks (GR #1471): a MarksFile over the
    # deployment's derived marks, re-read as the census
    # refresh rewrites it.
    marks = privacy.MarksFile(privacy_marks_path) \
        if privacy_marks_path else None
    handler = make_domain_handler(
        domain, surfaces, webhook_secret, config,
        view_scope, privacy_marks=marks)
    server = ThreadingHTTPServer((host, port), handler)
    stop = threading.Event()
    # The wake listener stands alone (GR #2776's
    # channel, Step 6e's form): no composer rides it —
    # every read binds the layer's views at read time,
    # and the listener's marks watch (GR #2580)
    # republishes the standing generation where the
    # layer's marks record moves, so the pages re-read
    # under the new record. The MarksFile above stands
    # for the credentialed read's pass — this serve's
    # own answers; the public read censors under the
    # layer's record, read at the read.
    domain.start_wake_listener(stop)
    # The standing sampler (GR #2010): the series'
    # writer on its own cadence, beside the refresher —
    # the viewer count is the handler's standing window,
    # read at each tick.
    domain.start_sampler(
        stop, viewers=lambda: handler._serve.viewers.count(time.time()))
    # The enrolment derivation cycle (GR #3040, leg 6):
    # the registry's enrolment record derived beside
    # the database, woken by the registry's own notices
    # on the read layer's channel — the Monitor cycle's
    # stood-down pass standing in the serve's estate,
    # in the form the SQL Design desk ruled.
    domain.start_enrolment_cycle(stop)
    # The estate cycles (GR #3040, leg 7): the four
    # cycles the landed consumers carried — landing,
    # revival, owner notes, condition route — seated
    # beside the database in the enrolment cycle's
    # form, on the Author's ruling that the consumer
    # classes be deleted and the cycles implemented
    # without them in the way. The estate's directory
    # is named first: the deployment directory this
    # serve stands in, where the landing cycle's
    # configuration stands.
    domain._estate_dir = Path(app_file).parent
    domain.start_landing_cycle(stop)
    domain.start_revival_cycle(stop)
    domain.start_ownernotes_cycle(stop)
    domain.start_condition_route_cycle(stop)
    # The wiring cycle (GR #3085): the trigger-firing
    # pass — the one landed consumer leg 7 did not
    # re-home, its VM unit retired with no estate
    # standing in its place — seated beside the
    # database in the same ear form, judging the
    # standing triggers on the domain channel.
    domain.start_wiring_cycle(stop)
    # The detection cycle (GR #3051): the bounded
    # died-unexpectedly instances' firing — the
    # reconciler's retired firing act for the pictured
    # kind, re-homed beside the database; its wakes
    # are the on-need pull's trigger.
    domain.start_detection_cycle(stop)
    # The divergence cycle (GR #3146): the divergence
    # derivation's newly standing instances routed to
    # their desks as wakes in the layer's standing
    # wake record — standing on the design and state
    # channels, the two channels a divergence can
    # open under, re-reading the derivation at the
    # asking.
    domain.start_divergence_cycle(stop)
    try:
        server.serve_forever()
    finally:
        stop.set()
        domain.close()


#: The carriage attempts (GR #3095): a publication
#: whose answer the carriage eats is re-fired up to
#: this many times in all before the act refuses. The
#: layer's land-once contract makes a re-fire safe —
#: worker rows key by name, observations dedupe on
#: source_key, a derived emission re-fires to the same
#: standing — and an HTTP answer of any status is
#: final, never re-fired.
_CARRIAGE_ATTEMPTS = 3


class _CarriageDown(RuntimeError):
    """Every carriage attempt closed without an answer
    (GR #3095): the write may stand on the layer — the
    statement never claims it does not."""


def _serve_connection(base_url: str, path: str, timeout: float):
    """One explicit connection to a deployment's serve,
    in the carriage form GR #3095's census proved.

    The publish clients in this module used to ride
    urllib, whose do_open sets ``Connection: close``
    on every request unconditionally. The serve
    honors the close and closes its socket after
    writing; through the deployment's Funnel front
    that teardown races the answer and eats it — in
    the census battery roughly a third of fresh-
    connection publications landed their write and
    never delivered their answer, while the same
    serve answered every direct publication and
    every publication on a connection that asked for
    no close. Here the connection is explicit: the
    proxy is drawn from the environment in urllib's
    own semantics (getproxies, the no_proxy bypass
    honored, a CONNECT tunnel for https), no close
    rides the request, the caller reads the answer's
    body whole, and the client closes its own side
    after the read — no answer bytes stand in flight
    when any teardown begins.

    Returns (connection, target, extra_headers): the
    request target to address on the connection (the
    absolute URI where a proxy carries an http
    request, the path otherwise) and any headers the
    carriage itself must carry."""
    import http.client

    parts = urllib.parse.urlsplit(base_url)
    scheme = (parts.scheme or "http").lower()
    host = parts.hostname or ""
    port = parts.port or (443 if scheme == "https" else 80)
    target = parts.path.rstrip("/") + path
    proxies = urllib.request.getproxies()
    proxy_url = None
    if host and not urllib.request.proxy_bypass(host):
        proxy_url = proxies.get(scheme) or None
    if not proxy_url:
        conn = (http.client.HTTPSConnection(host, port, timeout=timeout)
                if scheme == "https" else
                http.client.HTTPConnection(host, port, timeout=timeout))
        return conn, target, {}
    proxy = urllib.parse.urlsplit(
        proxy_url if "//" in proxy_url else "//" + proxy_url)
    proxy_host = proxy.hostname or ""
    proxy_port = proxy.port or 80
    auth = None
    if proxy.username:
        auth = base64.b64encode(
            f"{urllib.parse.unquote(proxy.username)}:"
            f"{urllib.parse.unquote(proxy.password or '')}".encode("utf-8")
        ).decode("ascii")
    if scheme == "https":
        conn = http.client.HTTPSConnection(
            proxy_host, proxy_port, timeout=timeout)
        tunnel = {}
        if auth:
            tunnel["Proxy-Authorization"] = f"Basic {auth}"
        conn.set_tunnel(host, port, headers=tunnel)
        return conn, target, {}
    conn = http.client.HTTPConnection(proxy_host, proxy_port, timeout=timeout)
    extra = {"Proxy-Authorization": f"Basic {auth}"} if auth else {}
    return conn, f"{scheme}://{host}:{port}{target}", extra


def _serve_post_once(base_url: str, path: str, signed: dict,
                     payload: dict, timeout: float) -> tuple[int, str]:
    """One carriage attempt: POST the payload and read
    the serve's answer whole. A carriage failure — the
    connection closing without an answer, a reset, a
    timeout — raises; an HTTP answer of any status
    returns (status, body)."""
    conn, target, extra = _serve_connection(base_url, path, timeout)
    try:
        conn.request(
            "POST", target,
            body=json.dumps(payload).encode("utf-8"),
            headers={**signed, "Content-Type": "application/json",
                     **extra})
        response = conn.getresponse()
        return response.status, response.read().decode("utf-8", "replace")
    finally:
        conn.close()


def _serve_words(text: str) -> str:
    """The serve's own words from an answer's body: its
    error field where the body is the serve's JSON,
    the body itself otherwise."""
    try:
        return str(json.loads(text).get("error", text))
    except ValueError:
        return text


def _serve_post(base_url: str, path: str, signed: dict, payload: dict,
                timeout: float, *, retry: bool) -> tuple[int, str]:
    """POST to a deployment's serve through the
    carriage (GR #3095): with ``retry``, a carriage
    failure re-fires up to the carriage attempts in
    all; without it, the first carriage failure
    raises. Either way the exhausted failure raises
    _CarriageDown naming the carriage and the
    uncertainty — the answer never arrived, and the
    write may stand on the layer."""
    import http.client

    attempts = _CARRIAGE_ATTEMPTS if retry else 1
    last: Exception | None = None
    for _ in range(attempts):
        try:
            return _serve_post_once(base_url, path, signed, payload, timeout)
        except (http.client.HTTPException, OSError) as exc:
            last = exc
    raise _CarriageDown(
        f"the serve's answer never arrived: the carriage closed "
        f"{'every attempt' if attempts > 1 else 'the attempt'} "
        f"({attempts} in all) without an answer — last: {last!r}. "
        f"The write may stand on the layer; read it back, or fire "
        f"the act again and the standing write answers")


def publish_event(base_url: str, signed: dict, event: dict) -> dict:
    """The wrapper's client: publish one event to a deployment's
    endpoint under a surface's signed headers. The server stamps
    the ingress from the surface it verified.

    The carriage is GR #3095's cured form (see
    _serve_connection): no close rides the request,
    and a carriage failure re-fires within the
    carriage attempts — the layer dedupes on the
    event's source_key, so a re-fire after an eaten
    answer lands once. A serve refusal raises
    RuntimeError carrying the serve's own words; a
    carriage that eats every answer raises
    _CarriageDown naming the uncertainty."""
    status, text = _serve_post(
        base_url, "/events", signed, event, 10, retry=True)
    if status >= 400:
        raise RuntimeError(
            f"the serve refused the publication: {_serve_words(text)}")
    return json.loads(text)


def post_delivery(base_url: str, signed: dict, delivery: dict) -> dict:
    """The delivery write's client (GR #2759): POST one
    delivery to a deployment's serve under a surface's
    signed headers, through the route whose sender is
    the verified presentation — the body carries no
    sender. The answer is the stood row in the read's
    form. A refusal raises RuntimeError carrying the
    serve's own words, so the caller answers in plain
    words and lands nothing.

    The carriage is GR #3095's cured form (see
    _serve_connection) — no close rides the request —
    but a delivery write is not re-fired: a delivery
    carries no dedupe key, so an eaten answer leaves
    the row's standing uncertain, and the raise names
    that instead of risking a second row."""
    try:
        status, text = _serve_post(
            base_url, "/deliveries", signed, delivery, 30, retry=False)
    except _CarriageDown as exc:
        raise RuntimeError(
            f"the serve could not be reached: {exc}") from exc
    if status >= 400:
        raise RuntimeError(
            f"the serve refused the delivery write: {_serve_words(text)}")
    return json.loads(text)


class DomainHandler(DomainHandlerOwner, BaseHTTPRequestHandler, DomainHandlerReads, DomainHandlerWrites, DomainHandlerDelivery, DomainHandlerDeclare, DomainHandlerBundle):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # the domain rows are the log
        pass

    # Compression's floor (GR #2420, slice 2): a body
    # smaller than this costs more in gzip framing and
    # CPU than the transfer it saves, so small answers
    # travel as they stand.
    _GZIP_FLOOR = 1024

    def _gzip_offered(self) -> bool:
        """Whether this request's Accept-Encoding admits
        gzip: an explicit gzip token governs, a star
        admits what no token names, and a q of 0 refuses
        in either place (RFC 9110 §12.5.3)."""
        gzip_q = None
        star_q = None
        for token in (self.headers.get("Accept-Encoding") or "").split(","):
            parts = [part.strip() for part in token.split(";")]
            if not parts or not parts[0]:
                continue
            quality = 1.0
            for param in parts[1:]:
                if param.startswith("q="):
                    try:
                        quality = float(param[2:])
                    except ValueError:
                        quality = 0.0
            if parts[0].lower() == "gzip":
                gzip_q = quality
            elif parts[0] == "*":
                star_q = quality
        if gzip_q is not None:
            return gzip_q > 0
        return bool(star_q)

    def _send(self, code: int, payload: dict, cors_origin: str = "*",
              headers: dict | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        # Compression (GR #2420, slice 2): the serve's
        # JSON answers travel gzipped when the reader
        # offers gzip — stage 1 measured the state
        # document at 7.6x under gzip, left on the table
        # by every answer the serve sent plain.
        if len(body) >= self._GZIP_FLOOR and self._gzip_offered():
            body = gzip.compress(body)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", cors_origin)
        self.end_headers()
        self.wfile.write(body)

    def _send_not_modified(self, etag: str, cors_origin: str = "*") -> None:
        """The conditional read's answer (GR #2420,
        slice 1): the reader's held generation stands, so
        no body travels and no composition ran. The
        status delimits the answer — no Content-Length
        stands on a 304."""
        self.send_response(304)
        self.send_header("ETag", etag)
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Access-Control-Allow-Origin", cors_origin)
        self.end_headers()

    def _send_page(self) -> None:
        # The deployment's own page (GR #1556, page.py),
        # rendered from this serve's own /state by the
        # page itself — the one HTML answer this serve
        # gives.
        body = PAGE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802 - the server's own naming
        if self._owner_options():
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", f"Authorization, Content-Type, If-None-Match, {SURFACE_HEADER}, {VERIFIER_HEADER}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _agent(self) -> str | None:
        header = self.headers.get("Authorization", "")
        self._surface = None
        if header.startswith("Bearer "):
            self._surface = self.__class__._serve.surfaces.verify(
                self.headers.get(SURFACE_HEADER, "").strip(), header[len("Bearer "):].strip(),
                self.headers.get(VERIFIER_HEADER, "").strip())
        return self._surface["key"] if self._surface else None

    def _desk(self, agent: str) -> str:
        return self._surface["desk"]

    def _viewer_identity(self) -> str:
        # The source identity the transport forwards:
        # the first X-Forwarded-For entry when a proxy
        # set one, else the peer address.
        forwarded = self.headers.get("X-Forwarded-For", "")
        if forwarded.strip():
            return forwarded.split(",")[0].strip()
        return self.client_address[0]

    def _body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def _refusal_receipt(self, key: str, detail: str) -> None:
        """One refused delivery's receipt, in the
        receipts rule's domain form (GR #1769): the
        trigger fire the triggers standing derives its
        failures from, latched per reason under the one
        receipts rule. Best-effort at
        the refusal point — the refusal's response
        stands whether or not it lands."""
        now = time.time()
        suppressed = self.__class__._serve.refusals.earn(key, now)
        if suppressed is None:
            return
        if suppressed:
            detail += (f"; {suppressed} more refused "
                       "inside the latch's hour")
        try:
            self.__class__._serve.domain.write_refusal("webhook", detail)
        except Exception:
            pass

