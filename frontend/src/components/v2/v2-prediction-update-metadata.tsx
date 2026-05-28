import {
  formatDataVersionTimestamp,
  formatJstTimestamp,
} from "@/lib/format-utils";

interface V2PredictionUpdateMetadataProps {
  snapshotAt: string;
  dataVersion: string;
  className?: string;
}

/** Dev 向け: 予測 run ごとのデータ更新・世代（§9.9.3） */
export function V2PredictionUpdateMetadata({
  snapshotAt,
  dataVersion,
  className,
}: V2PredictionUpdateMetadataProps) {
  return (
    <div className={className} data-testid="prediction-update-metadata">
      <p className="font-numeric tabular-nums">
        最終更新: {formatJstTimestamp(snapshotAt)}
      </p>
      <p className="font-numeric tabular-nums">
        データ世代: {formatDataVersionTimestamp(dataVersion)}
      </p>
    </div>
  );
}
