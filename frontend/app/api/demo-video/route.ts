import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { join } from "node:path";
import { Readable } from "node:stream";

export const runtime = "nodejs";

const videoPath = join(process.cwd(), "assets", "videos", "demo_video.mp4");

function rangeNotSatisfiable(fileSize: number): Response {
  return new Response(null, {
    status: 416,
    headers: {
      "Accept-Ranges": "bytes",
      "Content-Range": `bytes */${fileSize}`,
    },
  });
}

export async function GET(request: Request): Promise<Response> {
  const { size: fileSize } = await stat(videoPath);
  const rangeHeader = request.headers.get("range");
  const headers = new Headers({
    "Accept-Ranges": "bytes",
    "Cache-Control": "public, max-age=3600",
    "Content-Type": "video/mp4",
  });

  if (!rangeHeader) {
    headers.set("Content-Length", String(fileSize));
    return new Response(Readable.toWeb(createReadStream(videoPath)), { headers });
  }

  const match = /^bytes=(\d*)-(\d*)$/.exec(rangeHeader);
  if (!match || fileSize === 0 || (!match[1] && !match[2])) {
    return rangeNotSatisfiable(fileSize);
  }

  let start: number;
  let end: number;
  if (!match[1]) {
    const suffixLength = Number(match[2]);
    if (!Number.isSafeInteger(suffixLength) || suffixLength <= 0) {
      return rangeNotSatisfiable(fileSize);
    }
    start = Math.max(fileSize - suffixLength, 0);
    end = fileSize - 1;
  } else {
    start = Number(match[1]);
    end = match[2] ? Number(match[2]) : fileSize - 1;
    if (
      !Number.isSafeInteger(start) ||
      !Number.isSafeInteger(end) ||
      start >= fileSize ||
      end < start
    ) {
      return rangeNotSatisfiable(fileSize);
    }
    end = Math.min(end, fileSize - 1);
  }

  headers.set("Content-Length", String(end - start + 1));
  headers.set("Content-Range", `bytes ${start}-${end}/${fileSize}`);
  return new Response(Readable.toWeb(createReadStream(videoPath, { start, end })), {
    status: 206,
    headers,
  });
}
