interface RouterReplaceLike {
  replace: (href: string, options?: { scroll?: boolean }) => void;
}

/** Next.js Router と URL クエリを同期する（replaceState だと useSearchParams が更新されない）。 */
export function syncRaceListUrl(
  router: RouterReplaceLike,
  pathname: string,
  searchParams: URLSearchParams,
  options: { date?: string; course?: string | null },
): void {
  const params = new URLSearchParams(searchParams.toString());
  if (options.date) {
    params.set("date", options.date);
  }
  if (options.course) {
    params.set("course", options.course);
  } else if (options.course === null) {
    params.delete("course");
  }

  const query = params.toString();
  const nextUrl = query ? `${pathname}?${query}` : pathname;
  const currentQuery = searchParams.toString();
  const currentUrl = currentQuery ? `${pathname}?${currentQuery}` : pathname;
  if (nextUrl !== currentUrl) {
    router.replace(nextUrl, { scroll: false });
  }
}
