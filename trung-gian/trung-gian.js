// Máy trung gian giữa điện thoại và app Văn phòng AI (docs/thiet-ke/CLOUDFLARE.md).
// App nối sẵn vào /noi-may-tinh bằng WebSocket; mọi yêu cầu khác được chuyển qua đó. Không lưu nội dung.
// Mỗi tin là: một dòng JSON, "\n", rồi nội dung thô.
//   tới app:  {id, pt, duong, dau} | {id, than: true} + khúc | {id, het: true} | {id, huy: true}
//   từ app:   {id, ma, dau} | {id, than: true} + khúc | {id, het: true}
import { DurableObject } from "cloudflare:workers";

const DAU_CHUYEN = ["content-type", "cookie", "user-agent", "x-token"];
const TOI_DA = 45_000_000;  // bằng giới hạn của may_chu.py (tin kèm ảnh)
const MA_HOA = new TextEncoder(), GIAI_MA = new TextDecoder();

const goi_tin = (dau, than) => {
  const d = MA_HOA.encode(JSON.stringify(dau) + "\n");
  if (!than) return d;
  const ra = new Uint8Array(d.length + than.length);
  ra.set(d); ra.set(than, d.length);
  return ra;
};
const bao = (chu, ma) => new Response(
  `<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Văn phòng AI</title><p style="font: 18px sans-serif; padding: 24px">${chu}</p>`,
  { status: ma, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });

async function dung_khoa(yc, bam) {
  const khoa = (yc.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (!khoa || !/^[0-9a-f]{64}$/.test(bam || "")) return false;
  const h = new Uint8Array(await crypto.subtle.digest("SHA-256", MA_HOA.encode(khoa)));
  return crypto.subtle.timingSafeEqual(h, Uint8Array.from(bam.match(/../g), (x) => parseInt(x, 16)));
}

export default {
  async fetch(yc, env) {
    const duong = new URL(yc.url).pathname;
    if (duong.startsWith("/api/noi-bo/")) return bao("Không có.", 404);  // cửa của AI trên máy tính
    if (duong === "/noi-may-tinh" && !(await dung_khoa(yc, env.BAM_KHOA))) return bao("Sai khóa máy tính.", 403);
    return env.TRUNG_GIAN.getByName("mot").fetch(yc);
  },
};

export class TrungGian extends DurableObject {
  cho = new Map();  // id -> { tra, loi, dong }: yêu cầu đang chờ app trả lời

  async fetch(yc) {
    const u = new URL(yc.url);
    if (u.pathname === "/noi-may-tinh") {
      if (yc.headers.get("Upgrade") !== "websocket") return bao("Cần WebSocket.", 426);
      for (const cu of this.ctx.getWebSockets()) { this.mat_may(cu); cu.close(4000, "noi lai"); }
      const { 0: khach, 1: may } = new WebSocketPair();
      this.ctx.acceptWebSocket(may);  // kiểu ngủ được: không có việc thì không tính thời gian
      return new Response(null, { status: 101, webSocket: khach });
    }
    const may = this.ctx.getWebSockets().find((x) => x.readyState === WebSocket.OPEN);
    if (!may) return bao("Máy tính chưa kết nối. Kiểm tra máy tính đang bật, app đang mở và đã bật điều khiển từ điện thoại.", 503);
    if (Number(yc.headers.get("Content-Length") || 0) > TOI_DA) return bao("Dữ liệu quá lớn.", 413);

    const id = crypto.randomUUID();  // không dùng số đếm: ngủ dậy là đếm lại từ đầu
    const dau = { "x-forwarded-for": yc.headers.get("CF-Connecting-IP") || "cloudflare" };
    for (const k of DAU_CHUYEN) if (yc.headers.has(k)) dau[k] = yc.headers.get(k);
    const tra_loi = new Promise((tra) => this.cho.set(id, { may, tra, dong: null }));
    const huy = () => { if (this.cho.delete(id)) this.gui(may, goi_tin({ id, huy: true })); };
    this.cho.get(id).huy = huy;
    this.gui(may, goi_tin({ id, pt: yc.method, duong: u.pathname + u.search, dau }));
    try {
      let tong = 0;
      if (yc.body) for await (const khuc of yc.body) {
        if ((tong += khuc.length) > TOI_DA) { huy(); return bao("Dữ liệu quá lớn.", 413); }
        this.gui(may, goi_tin({ id, than: true }, khuc));
      }
    } catch (_) { huy(); return bao("Mất kết nối giữa chừng.", 400); }
    this.gui(may, goi_tin({ id, het: true }));
    return tra_loi;
  }

  gui(may, tin) { try { may.send(tin); } catch (_) { this.mat_may(may); } }

  webSocketMessage(may, tin) {
    const b = typeof tin === "string" ? MA_HOA.encode(tin) : new Uint8Array(tin);
    const cat = b.indexOf(10);
    const d = JSON.parse(GIAI_MA.decode(b.subarray(0, cat)));
    const c = this.cho.get(d.id);
    if (!c || c.may !== may) return;
    if (d.ma) {
      const than = new ReadableStream({ start: (x) => { c.dong = x; }, cancel: c.huy });
      const rong = [204, 303, 304].includes(d.ma);
      c.tra(new Response(rong ? null : than, { status: d.ma, headers: d.dau }));
    } else if (d.than) c.dong.enqueue(b.slice(cat + 1));
    else if (d.het) { this.cho.delete(d.id); c.dong.close(); }
  }

  mat_may(may) {
    for (const [id, c] of this.cho) if (c.may === may) {
      this.cho.delete(id);
      if (c.dong) c.dong.error(new Error("mat may tinh")); else c.tra(bao("Máy tính vừa mất kết nối. Hãy tải lại trang.", 503));
    }
  }
  webSocketClose(may) { this.mat_may(may); }
  webSocketError(may) { this.mat_may(may); }
}
