import type {
  LatestPredictionResponse,
  PredictionTicket,
  RaceDetail,
} from "./types";
import { getBetTypeLabel } from "./bet-types";
import { ApiClientError } from "./api-client";
export const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white",
  G2: "bg-blue-600 text-white",
  G3: "bg-green-600 text-white",
};

export type NoBetStatus = "warn" | "stop";

export function getNoBetStatusLabel(status: NoBetStatus): string {
  return status === "stop" ? "停止" : "警告";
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

/** JRA 形式の 100 円あたり払戻から「払戻倍率x.x倍」ラベルを生成する。 */
export function formatPayoutMultipleLabel(payoutAmountPer100: number): string {
  return `払戻倍率${(payoutAmountPer100 / 100).toFixed(1)}倍`;
}

/** payouts.popularity 由来の人気表記（例: 3人気）。欠損時は null。 */
export function formatPayoutPopularityLabel(
  popularity: number | null | undefined,
): string | null {
  if (
    typeof popularity !== "number" ||
    !Number.isFinite(popularity) ||
    popularity <= 0
  ) {
    return null;
  }
  return `${popularity}人気`;
}

/** 的中馬券行: 人気 + 払戻倍率（例: 2人気・払戻倍率5.5倍）。人気欠損時は払戻倍率のみ。 */
export function formatPayoutHitAuxLabel(
  payoutAmountPer100: number,
  popularity?: number | null,
): string {
  const multipleLabel = formatPayoutMultipleLabel(payoutAmountPer100);
  const popularityLabel = formatPayoutPopularityLabel(popularity);
  return popularityLabel
    ? `${popularityLabel}・${multipleLabel}`
    : multipleLabel;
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
    if (ticket.bet_type === "wide" || ticket.bet_type === "quinella") {
      const sep = PAT_HYPHEN_HORSE_SEP;
      const a = {
        n: ticket.horse_number,
        name: ticket.horse_name,
      };
      const b = {
        n: extended.horse_number_2,
        name: extended.horse_name_2,
      };
      const [first, second] = a.n <= b.n ? [a, b] : [b, a];
      return `${first.n}番 ${first.name}${sep}${second.n}番 ${second.name}`;
    }
    return `${ticket.horse_number}番 ${ticket.horse_name}${PAT_ORDERED_HORSE_SEP}${extended.horse_number_2}番 ${extended.horse_name_2}`;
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
    if (ticket.bet_type === "wide" || ticket.bet_type === "quinella") {
      const sep = PAT_HYPHEN_HORSE_SEP;
      const a = { n: ticket.horse_number, name: ticket.horse_name };
      const b = {
        n: extended.horse_number_2,
        name: extended.horse_name_2,
      };
      const [first, second] = a.n <= b.n ? [a, b] : [b, a];
      return `${first.n} ${first.name}${sep}${second.n} ${second.name}`;
    }
    return `${ticket.horse_number} ${ticket.horse_name}${PAT_ORDERED_HORSE_SEP}${extended.horse_number_2} ${extended.horse_name_2}`;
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
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "wide":
    case "quinella":
      if (partner != null) {
        const lo = Math.min(axis, partner);
        const hi = Math.max(axis, partner);
        const hyp = PAT_HYPHEN_HORSE_SEP;
        return {
          compact: `${lo}${hyp}${hi}`,
          label: `${getBetTypeLabel(ticket.bet_type)} ${lo}番${hyp}${hi}番`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "exacta":
      if (partner != null) {
        const ord = PAT_ORDERED_HORSE_SEP;
        return {
          compact: `${axis}${ord}${partner}`,
          label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番${ord}${partner}番`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "trio": {
      const third = extended.horse_number_3;
      const trioLabel = getBetTypeLabel("trio");
      if (partner != null && third != null) {
        const hyp = PAT_HYPHEN_HORSE_SEP;
        const body = `${axis}番${hyp}${partner}番${hyp}${third}番`;
        return {
          compact: `${axis}×${partner}×${third}`,
          label: `${trioLabel} ${body}(順不同)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${trioLabel} ${axis}番`,
      };
    }
    case "trifecta": {
      const third = extended.horse_number_3;
      const trifectaLabel = getBetTypeLabel("trifecta");
      if (partner != null && third != null) {
        const sep = PAT_ORDERED_HORSE_SEP;
        const numsCompact = `${axis}${sep}${partner}${sep}${third}`;
        const numsLabel = `${axis}番${sep}${partner}番${sep}${third}番`;
        return {
          compact: numsCompact,
          label: `${trifectaLabel} ${numsLabel}`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${trifectaLabel} ${axis}番`,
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

/** 発走日時（JST）の解釈に使う最小フィールド */
type RacePostSchedule = Pick<RaceDetail, "race_date" | "start_time">;

/**
 * 発走時刻（`race_date` + `start_time`、JST）の UNIX エポック ms。
 * 解けないときは null。
 */
export function racePostTimeEpochMs(schedule: RacePostSchedule): number | null {
  const dateStr = (schedule.race_date ?? "").trim();
  const timeRaw = (schedule.start_time ?? "").trim();
  if (!dateStr) return null;
  const m = timeRaw.match(/^(\d{1,2}):(\d{2})$/);
  if (!m) return null;
  const hour = Number.parseInt(m[1], 10);
  const minute = Number.parseInt(m[2], 10);
  if (
    !Number.isFinite(hour) ||
    !Number.isFinite(minute) ||
    hour < 0 ||
    hour > 23 ||
    minute < 0 ||
    minute > 59
  ) {
    return null;
  }
  const hh = String(hour).padStart(2, "0");
  const mm = String(minute).padStart(2, "0");
  const ms = Date.parse(`${dateStr}T${hh}:${mm}:00+09:00`);
  return Number.isFinite(ms) ? ms : null;
}

/**
 * 「発走の N 分前」に相当する瞬間の JST 表記（`YYYY-MM-DD HH:mm:ss`）。
 * 発走時刻が解けないときは null。
 */
export function formatOddsSnapshotJstFromRaceSchedule(
  schedule: RacePostSchedule,
  minutesBeforeStart: number,
): string | null {
  if (!Number.isFinite(minutesBeforeStart)) return null;
  const postMs = racePostTimeEpochMs(schedule);
  if (postMs == null) return null;
  const snapMs = postMs - minutesBeforeStart * 60 * 1000;
  return formatJstTimestamp(new Date(snapMs).toISOString());
}

/**
 * 時点推定の「N 分前」に、発走から差し引いた JST の実日時を併記する。
 * レース情報で発走が解けないときは分前のみ。
 */
export function formatMinutesBeforeStartWithJst(
  schedule: RacePostSchedule | null | undefined,
  minutesBeforeStart: number | null | undefined,
  options?: { forAppliedOdds?: boolean },
): string {
  if (minutesBeforeStart == null) return "不明";
  if (options?.forAppliedOdds) {
    const parts = getAppliedOddsReferenceParts(schedule, minutesBeforeStart);
    if (!parts) return "不明";
    return parts.jst ? `${parts.relative}（${parts.jst}）` : parts.relative;
  }
  if (minutesBeforeStart < 0) {
    return `発走後 ${Math.abs(minutesBeforeStart)} 分`;
  }
  if (minutesBeforeStart === 0) {
    const rel = "発走時点";
    if (!schedule) return rel;
    const jst = formatOddsSnapshotJstFromRaceSchedule(schedule, 0);
    return jst ? `${rel}（${jst}）` : rel;
  }
  const rel = `${minutesBeforeStart}分前`;
  if (!schedule) return rel;
  const jst = formatOddsSnapshotJstFromRaceSchedule(
    schedule,
    minutesBeforeStart,
  );
  return jst ? `${rel}（${jst}）` : rel;
}

/** 監査表示用: 参照オッズの相対表記と JST 実日時（併記可能なときのみ） */
export type AppliedOddsReferenceParts = {
  relative: string;
  jst: string | null;
};

/**
 * 参照オッズの発走前分数から相対ラベルを組み立てる（0 = 発走時点）。
 */
export function formatAppliedOddsRelativeLabel(
  appliedMinutesBefore: number,
): string {
  if (appliedMinutesBefore === 0) {
    return "発走時点";
  }
  if (appliedMinutesBefore < 0) {
    return "発走前（時点不明）";
  }
  return `発走 ${appliedMinutesBefore} 分前 時点`;
}

/**
 * 監査表示用: 参照オッズラベルを相対表記と JST に分解する。
 * `appliedMinutesBefore` が null のときは null。負値は旧データ向けに JST を出さない。
 */
export function getAppliedOddsReferenceParts(
  schedule: RacePostSchedule | null | undefined,
  appliedMinutesBefore: number | null | undefined,
): AppliedOddsReferenceParts | null {
  if (appliedMinutesBefore == null) return null;
  const relative = formatAppliedOddsRelativeLabel(appliedMinutesBefore);
  if (!schedule || appliedMinutesBefore < 0) return { relative, jst: null };
  const jst = formatOddsSnapshotJstFromRaceSchedule(
    schedule,
    appliedMinutesBefore,
  );
  return { relative, jst };
}

/**
 * 監査表示用: 参照オッズの相対表記に JST 実日時を括弧で併記する。
 * 例: `発走 2710 分前 時点（2026-05-29 18:29:00）`
 */
export function formatAppliedOddsReferenceLabel(
  schedule: RacePostSchedule | null | undefined,
  appliedMinutesBefore: number | null | undefined,
): string {
  const parts = getAppliedOddsReferenceParts(schedule, appliedMinutesBefore);
  if (!parts) return "—";
  return parts.jst ? `${parts.relative}（${parts.jst}）` : parts.relative;
}

/**
 * レース API（`RaceSummary` / `RaceDetail`）の `race_name` を画面表示用に整える。
 * サーバー側 `race_service._build_race_name` が bracket / raw / short / netkeiba を踏まえて決定した値が入る。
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
 * レース詳細 sticky ヘッダ 1 行目: 日付（曜・JST）。
 * 例: `2026年5月26日(月)`
 */
export function formatRaceHeaderDate(raceDate: string): string {
  const dateStr = (raceDate ?? "").trim();
  if (!dateStr) return "--";
  const instant = new Date(`${dateStr}T12:00:00+09:00`);
  if (Number.isNaN(instant.getTime())) return dateStr;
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
  return `${dateFmt.format(instant)}(${weekdayFmt.format(instant)})`;
}

/**
 * レース詳細 sticky ヘッダ 1 行目: 発走時刻ラベル。
 * 例: `15:40 発走`
 */
export function formatRaceStartTimeLabel(startTime: string): string {
  const timeRaw = (startTime ?? "").trim();
  if (!timeRaw || timeRaw === "--:--") return "--";
  const timeShort = /^\d{1,2}:\d{2}/.test(timeRaw)
    ? timeRaw.slice(0, 5)
    : timeRaw;
  return `${timeShort} 発走`;
}

/**
 * レース詳細 sticky ヘッダ 1 行目: 開催回・競馬場・日目。
 * 例: `2回 東京 10日目`（回/日目が欠けるときは競馬場名のみ）
 */
export function formatRaceMeetingDayLabel(
  race: Pick<RaceDetail, "course_name" | "round_number" | "day_number">,
): string {
  const course = race.course_name?.trim() || "--";
  const roundNum = race.round_number;
  const dayNum = race.day_number;
  const hasMeeting =
    roundNum != null &&
    dayNum != null &&
    Number.isFinite(roundNum) &&
    Number.isFinite(dayNum) &&
    roundNum > 0 &&
    dayNum > 0;
  if (hasMeeting) {
    return `${roundNum}回 ${course} ${dayNum}日目`;
  }
  return course;
}

/** sticky ヘッダ 1 行目: 条件行（md 以上。API の condition_line） */
export function formatRaceStickyHeaderConditionLine(race: RaceDetail): string {
  return race.condition_line?.trim() ?? "";
}

/** sticky ヘッダ 1 行目: 日時 + 開催表記（モバイルまで表示する部分） */
export function formatRaceStickyHeaderMetaBase(race: RaceDetail): string {
  const date = formatRaceHeaderDate(race.race_date);
  const time = formatRaceStartTimeLabel(race.start_time);
  const meeting = formatRaceMeetingDayLabel(race);
  return `${date} ${time}\u3000${meeting}`;
}

/**
 * sticky ヘッダ 2 行目（レース名直下）: 芝/ダ・距離・コース・頭数・天候・馬場。
 * 例: `芝2400m(右 B) / 16頭 / 曇 / 良`
 */
export function formatRaceStickyHeaderRaceSubtitle(race: RaceDetail): string {
  const track = race.track_type?.trim() || "--";
  const distance = race.distance > 0 ? `${race.distance}m` : "--";
  const courseLabel = race.course_label?.trim() ?? "";
  const count = race.starter_count > 0 ? `${race.starter_count}頭` : "--";
  const weather = race.weather?.trim() || "--";
  const trackCondition = race.track_condition?.trim() || "--";
  const distancePart = `${track}${distance}${courseLabel}`;
  return `${distancePart} / ${count} / ${weather} / ${trackCondition}`;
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

/**
 * 出馬表見出しの括弧書き（表示中予測 run の snapshot_at = 予測実行日時、JST）。
 * DB 鮮度の「最終更新」と混同しないよう「予測日時」とする。
 * 表示可能な情報がないときは空文字を返す。
 */
export function formatRaceEntryTableAsOfParenthetical(
  prediction: LatestPredictionResponse,
): string {
  const predictedAt = formatJstTimestamp(prediction.snapshot_at);
  if (predictedAt === "--") return "";
  return `（予測日時: ${predictedAt}）`;
}

/**
 * 予測未選択時の出馬表見出し括弧書き（DB 最終更新時刻）。
 */
export function formatRaceEntryTableDbFreshnessParenthetical(
  race: RaceDetail,
): string {
  const updated = formatLastUpdatedText(race);
  if (updated === "--") return "";
  return `（最終更新: ${updated}）`;
}

export function getErrorMessage(err: unknown, fallbackMessage: string): string {
  if (err instanceof ApiClientError && err.detail) {
    return `${err.detail.message} (${err.detail.code})`;
  }
  if (err instanceof Error) return err.message;
  return fallbackMessage;
}
