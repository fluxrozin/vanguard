import type { PredictionTicket, RaceDetail } from "./types";
import { getBetTypeLabel } from "./bet-types";
import { ApiClientError } from "./api-client";

export const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white",
  G2: "bg-blue-600 text-white",
  G3: "bg-green-600 text-white",
};

export type NoBetStatus = "warn" | "stop";

export function getNoBetStatusLabel(status: NoBetStatus): string {
  return status === "stop" ? "STOP" : "WARN";
}

export function getNoBetStatusClass(status: NoBetStatus): string {
  return status === "stop"
    ? "bg-red-100 text-red-800 border-red-300"
    : "bg-amber-100 text-amber-800 border-amber-300";
}

export type ExtendedPredictionTicket = PredictionTicket & {
  horse_number_2?: number | null;
  horse_name_2?: string | null;
  horse_number_3?: number | null;
  horse_name_3?: string | null;
};

/** 馬単・三連単など順序付きの馬番連結（前後にスペース） */
export const PAT_ORDERED_HORSE_SEP = " > ";
/** ワイド・馬連・三連複などハイフン連結（前後にスペース） */
export const PAT_HYPHEN_HORSE_SEP = " - ";

export function formatYen(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "--";
  }
  return `${new Intl.NumberFormat("ja-JP").format(value)}円`;
}

export function formatTicketSelection(ticket: PredictionTicket): string {
  const extended = ticket as ExtendedPredictionTicket;
  const isPairBet =
    ticket.bet_type === "wide" ||
    ticket.bet_type === "quinella" ||
    ticket.bet_type === "exacta";
  const isTripleBet =
    ticket.bet_type === "trio" || ticket.bet_type === "trifecta";

  if (isTripleBet && extended.horse_number_2 && extended.horse_number_3) {
    const n2 = `${extended.horse_number_2}番 ${extended.horse_name_2 ?? ""}`;
    const n3 = `${extended.horse_number_3}番 ${extended.horse_name_3 ?? ""}`;
    const sep =
      ticket.bet_type === "trifecta"
        ? PAT_ORDERED_HORSE_SEP
        : PAT_HYPHEN_HORSE_SEP;
    return `${ticket.horse_number}番 ${ticket.horse_name}${sep}${n2}${sep}${n3}`;
  }
  if (isPairBet && extended.horse_number_2 && extended.horse_name_2) {
    const sep =
      ticket.bet_type === "exacta"
        ? PAT_ORDERED_HORSE_SEP
        : PAT_HYPHEN_HORSE_SEP;
    return `${ticket.horse_number}番 ${ticket.horse_name}${sep}${extended.horse_number_2}番 ${extended.horse_name_2}`;
  }
  return `${ticket.horse_number}番 ${ticket.horse_name}`;
}

/** スマホ向け: 馬番の後ろに「番」を付けず、名前のみを並べる。 */
export function formatTicketSelectionCompact(ticket: PredictionTicket): string {
  const extended = ticket as ExtendedPredictionTicket;
  const isPairBet =
    ticket.bet_type === "wide" ||
    ticket.bet_type === "quinella" ||
    ticket.bet_type === "exacta";
  const isTripleBet =
    ticket.bet_type === "trio" || ticket.bet_type === "trifecta";

  if (isTripleBet && extended.horse_number_2 && extended.horse_number_3) {
    const n2 = `${extended.horse_number_2} ${extended.horse_name_2 ?? ""}`;
    const n3 = `${extended.horse_number_3} ${extended.horse_name_3 ?? ""}`;
    const sep =
      ticket.bet_type === "trifecta"
        ? PAT_ORDERED_HORSE_SEP
        : PAT_HYPHEN_HORSE_SEP;
    return `${ticket.horse_number} ${ticket.horse_name}${sep}${n2}${sep}${n3}`;
  }
  if (isPairBet && extended.horse_number_2 && extended.horse_name_2) {
    const sep =
      ticket.bet_type === "exacta"
        ? PAT_ORDERED_HORSE_SEP
        : PAT_HYPHEN_HORSE_SEP;
    return `${ticket.horse_number} ${ticket.horse_name}${sep}${extended.horse_number_2} ${extended.horse_name_2}`;
  }
  return `${ticket.horse_number} ${ticket.horse_name}`;
}

export function buildTicketKey(ticket: PredictionTicket): string {
  const extended = ticket as ExtendedPredictionTicket;
  const n2 = extended.horse_number_2 ?? 0;
  const n3 = extended.horse_number_3 ?? 0;
  return `${ticket.race_id}-${ticket.bet_type}-${ticket.horse_number}-${n2}-${n3}`;
}

export function formatPatInstruction(ticket: PredictionTicket): {
  compact: string;
  label: string;
} {
  const extended = ticket as ExtendedPredictionTicket;
  const axis = ticket.horse_number;
  const partner = extended.horse_number_2;

  switch (ticket.bet_type) {
    case "win":
    case "show":
      return {
        compact: `${axis}`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}`,
      };
    case "wide":
    case "quinella":
      if (partner != null) {
        return {
          compact: `${axis}番×${partner}番`,
          label: `${getBetTypeLabel(ticket.bet_type)} 軸${axis}番${PAT_HYPHEN_HORSE_SEP}相手${partner}番`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "exacta":
      if (partner != null) {
        return {
          compact: `${axis}番${PAT_ORDERED_HORSE_SEP}${partner}番`,
          label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番${PAT_ORDERED_HORSE_SEP}${partner}番(1着${PAT_ORDERED_HORSE_SEP}2着)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "trio": {
      const third = extended.horse_number_3;
      if (partner != null && third != null) {
        return {
          compact: `${axis}×${partner}×${third}`,
          label: `三連複 ${axis}${PAT_HYPHEN_HORSE_SEP}${partner}${PAT_HYPHEN_HORSE_SEP}${third}(順不同)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `三連複 ${axis}番`,
      };
    }
    case "trifecta": {
      const third = extended.horse_number_3;
      if (partner != null && third != null) {
        return {
          compact: `${axis}${PAT_ORDERED_HORSE_SEP}${partner}${PAT_ORDERED_HORSE_SEP}${third}`,
          label: `三連単 ${axis}${PAT_ORDERED_HORSE_SEP}${partner}${PAT_ORDERED_HORSE_SEP}${third}(1着${PAT_ORDERED_HORSE_SEP}2着${PAT_ORDERED_HORSE_SEP}3着)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `三連単 ${axis}番`,
      };
    }
    default:
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
  }
}

function formatJstParts(
  value: string | null | undefined,
): { datePart: string; timePart: string } | null {
  if (!value) return null;
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return null;
  const formatter = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
  const parts = formatter.formatToParts(parsed);
  const map = new Map(parts.map((part) => [part.type, part.value]));
  return {
    datePart: `${map.get("year") ?? "0000"}-${map.get("month") ?? "00"}-${map.get("day") ?? "00"}`,
    timePart: `${map.get("hour") ?? "00"}:${map.get("minute") ?? "00"}:${map.get("second") ?? "00"}`,
  };
}

export function formatJstTimestamp(value: string | null | undefined): string {
  const p = formatJstParts(value);
  return p ? `${p.datePart} ${p.timePart}` : "--";
}

export function formatDataVersionTimestamp(
  value: string | null | undefined,
): string {
  if (!value) return "--";
  const [timestamp] = value.split("#");
  return formatJstTimestamp(timestamp);
}

/**
 * レース API（`RaceSummary` / `RaceDetail`）の `race_name` を画面表示用に整える。
 * サーバー側 `race_service._build_race_name` が raw / short / netkeiba を踏まえて決定した値が入る。
 * 一覧・PAT 見出しなどで同一表記に揃える。
 */
export function formatRaceDisplayName(race: {
  race_name: string;
  race_number: number;
}): string {
  const trimmed = race.race_name.trim();
  if (trimmed.length > 0) {
    return trimmed;
  }
  return `${race.race_number}R`;
}

/**
 * PAT パネル見出し用: 日付（曜・JST）・発走時刻・開催表記・R。
 * round_number / day_number が両方あるときは「3回中山3日 3R」形式とする。
 * レース名は {@link formatRaceDisplayName} で別行に出す（重複を避けるため本行には含めない）。
 */
export function formatPatPanelRaceHeading(race: RaceDetail): string {
  const instant = new Date(`${race.race_date}T12:00:00+09:00`);
  const dateFmt = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  const weekdayFmt = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    weekday: "narrow",
  });
  const dateStr = dateFmt.format(instant);
  const weekdayKanji = weekdayFmt.format(instant);
  const timeRaw = race.start_time.trim();
  const timeShort = /^\d{2}:\d{2}/.test(timeRaw)
    ? timeRaw.slice(0, 5)
    : timeRaw;
  const n = race.race_number;
  const roundNum = race.round_number;
  const dayNum = race.day_number;
  const hasMeeting =
    roundNum != null &&
    dayNum != null &&
    Number.isFinite(roundNum) &&
    Number.isFinite(dayNum) &&
    roundNum > 0 &&
    dayNum > 0;
  const sessionLabel = hasMeeting
    ? `${roundNum}回${race.course_name}${dayNum}日 ${n}R`
    : `${race.course_name} ${n}R`;
  return `${dateStr}(${weekdayKanji}) ${timeShort}\u3000${sessionLabel}`;
}

export function formatLastUpdatedText(race: RaceDetail): string {
  const maxTs = race.db_data_timestamp_max ?? race.db_data_timestamp;
  const minTs = race.db_data_timestamp_min;
  if (!maxTs) return "--";

  const isSame =
    minTs &&
    !Number.isNaN(new Date(minTs).getTime()) &&
    !Number.isNaN(new Date(maxTs).getTime()) &&
    new Date(minTs).getTime() === new Date(maxTs).getTime();

  if (!minTs || isSame) return formatJstTimestamp(maxTs);

  const minParts = formatJstParts(minTs);
  const maxParts = formatJstParts(maxTs);
  if (!minParts || !maxParts) {
    return `${formatJstTimestamp(minTs)} ～ ${formatJstTimestamp(maxTs)}`;
  }
  if (minParts.datePart === maxParts.datePart) {
    return `${minParts.datePart} ${minParts.timePart} ～ ${maxParts.timePart}`;
  }
  return `${minParts.datePart} ${minParts.timePart} ～ ${maxParts.datePart} ${maxParts.timePart}`;
}

export function getErrorMessage(err: unknown, fallbackMessage: string): string {
  if (err instanceof ApiClientError && err.detail) {
    return `${err.detail.message} (${err.detail.code})`;
  }
  if (err instanceof Error) return err.message;
  return fallbackMessage;
}
