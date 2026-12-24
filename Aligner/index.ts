// Upgraded Lyrics' "Sync this song with AI", on Composer's auto-align (AGPL-3.0).
// It listens to the full mix: isolating the vocals first took minutes without a usable GPU and barely helped.
import { hubertfaAligner } from "@/audio/alignment/hubertfa/hubertfa-aligner";
import { mixToMono } from "@/audio/onset-detection";
import { decodeFileToFloat32 } from "@/audio/separation/audio-codec";
import type { AnchorChain } from "@/domain/alignment/anchor";
import { lineReadingFor } from "@/domain/alignment/language";
import { alignJob } from "@/stores/alignment-line";
import { planLines } from "@/stores/alignment-plan";
import { setModelBase } from "./models";

interface InputLine {
  text: string;
  /** Seconds. An end equal to the begin means "until the next line". */
  begin: number;
  end: number;
}
interface TimedWord {
  text: string;
  begin: number;
  end: number;
  joinsNext: boolean;
}
interface Options {
  modelBase: string;
  /** The song's length in seconds; audio of another length is another recording. */
  duration: number;
  signal: AbortSignal;
  onProgress: (stage: "download" | "words", done: number, total: number) => void;
}

const MAX_LENGTH_DIFFERENCE = 3;

/** Word timing for each line, or null for a line the model couldn't place. */
export async function alignSong(audio: Blob, lines: InputLine[], options: Options): Promise<(TimedWord[] | null)[]> {
  const { signal, onProgress } = options;
  const { channels, sampleRate, numFrames } = await decodeFileToFloat32(audio);
  if (Math.abs(numFrames / sampleRate - options.duration) > MAX_LENGTH_DIFFERENCE) throw new Error("wrong-length");
  signal.throwIfAborted();
  const pcm = { samples: mixToMono(channels), sampleRate };

  const song = lines.map((line, i) => ({
    id: String(i),
    tracks: [
      {
        id: `t${i}`,
        role: "main" as const,
        agentId: "v1",
        begin: line.begin,
        end: line.end,
        syllables: [{ id: `s${i}`, text: line.text, sep: "", joinsNext: false }],
      },
    ] as const,
  }));
  const planned = planLines(song, undefined, false);
  const result: (TimedWord[] | null)[] = lines.map(() => null);
  setModelBase(options.modelBase);
  try {
    await hubertfaAligner.prepare((done, total) => onProgress("download", done, total), signal, {
      japanese: false,
      modelId: "hubertfa-v007",
    });
    const ctx = { aligner: hubertfaAligner, pcm, reading: lineReadingFor(undefined, song), signal, anchors: true, smooth: true };
    let chain: AnchorChain | null = null;
    for (const [i, plan] of planned.entries()) {
      const aligned = await alignJob(plan, ctx, chain);
      chain = aligned.chain;
      if (aligned.timings && !aligned.result.fellBack) {
        result[Number(plan.line.id)] = aligned.timings.map(({ text, begin, end, joinsNext }) => ({ text, begin, end, joinsNext }));
      }
      onProgress("words", i + 1, planned.length);
    }
  } finally {
    hubertfaAligner.release();
  }
  return result;
}
