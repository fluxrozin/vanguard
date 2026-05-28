/** Dev UI（§9.11）の有効化判定。本番 Docker では既定 off。 */
export function isDevUiEnabled(): boolean {
  return process.env.VANGUARD_DEV_UI_ENABLED === "1";
}

/** middleware 用: モバイル UA を拒否する（§9.11.4）。 */
export function isMobileUserAgent(
  userAgent: string | null | undefined,
): boolean {
  if (!userAgent) {
    return false;
  }
  return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini|Mobile/i.test(
    userAgent,
  );
}

export const DEV_UI_BASE_PATH = "/dev/pro";
