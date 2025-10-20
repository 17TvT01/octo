import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";

type FeedbackTone = "info" | "warning";

const TABLE_PARAM_NAME = (import.meta.env.VITE_TABLE_PARAM_NAME || "table").trim() || "table";
const ORDER_URL = (import.meta.env.VITE_ORDER_URL || "").trim();
const SUPPORT_PHONE = (import.meta.env.VITE_SUPPORT_PHONE || "").trim();

const getTableFromLocation = (paramName: string) => {
  const params = new URLSearchParams(window.location.search);
  return params.get(paramName)?.trim() || "";
};

const applyTableToUrl = (url: string, paramName: string, tableValue: string) => {
  try {
    const target = new URL(url, window.location.origin);
    if (tableValue) {
      target.searchParams.set(paramName, tableValue);
    }
    return target.toString();
  } catch {
    return "";
  }
};

const updateTableInLocation = (paramName: string, tableValue: string) => {
  const current = new URL(window.location.href);
  if (tableValue) {
    current.searchParams.set(paramName, tableValue);
  } else {
    current.searchParams.delete(paramName);
  }
  window.history.replaceState({}, "", current.toString());
};

function FeedbackBanner({ message, tone }: { message: string; tone: FeedbackTone }) {
  return (
    <div className={`feedback feedback--${tone}`}>
      <span>{message}</span>
    </div>
  );
}

function formatTableLabel(value: string) {
  return value ? `Bàn ${value}` : "Chưa xác định";
}

function App() {
  const initialTable = useMemo(() => getTableFromLocation(TABLE_PARAM_NAME), []);
  const [tableId, setTableId] = useState(initialTable);
  const [manualInput, setManualInput] = useState(initialTable);
  const [feedback, setFeedback] = useState<{ tone: FeedbackTone; text: string } | null>(null);
  const feedbackTimer = useRef<number | undefined>(undefined);

  const showFeedback = useCallback((tone: FeedbackTone, text: string) => {
    setFeedback({ tone, text });
    window.clearTimeout(feedbackTimer.current);
    feedbackTimer.current = window.setTimeout(() => setFeedback(null), 3200);
  }, []);

  useEffect(
    () => () => {
      window.clearTimeout(feedbackTimer.current);
    },
    [],
  );

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const cleaned = manualInput.trim();
    setTableId(cleaned);
    updateTableInLocation(TABLE_PARAM_NAME, cleaned);
    showFeedback("info", cleaned ? `Đã cập nhật sang bàn ${cleaned}.` : "Đã xoá số bàn.");
  };

  const handleCopyLink = async () => {
    const shareLink =
      tableId && tableId.length > 0
        ? applyTableToUrl(window.location.origin + window.location.pathname, TABLE_PARAM_NAME, tableId)
        : window.location.href;
    try {
      await navigator.clipboard.writeText(shareLink);
      showFeedback("info", "Đã sao chép đường dẫn chia sẻ.");
    } catch {
      showFeedback("warning", "Không thể sao chép. Hãy giữ để chọn toàn bộ.");
    }
  };

  const handleStartOrder = () => {
    if (!ORDER_URL) {
      showFeedback("warning", "Chưa cấu hình link menu. Thêm biến môi trường VITE_ORDER_URL.");
      return;
    }
    if (!tableId) {
      showFeedback("warning", "Vui lòng nhập số bàn trước khi đặt món.");
      return;
    }
    const target = applyTableToUrl(ORDER_URL, TABLE_PARAM_NAME, tableId);
    if (!target) {
      showFeedback("warning", "Không thể mở link đặt món. Vui lòng kiểm tra cấu hình.");
      return;
    }
    window.location.href = target;
  };

  const handleCallStaff = () => {
    if (!SUPPORT_PHONE) {
      showFeedback("warning", "Chưa cấu hình số điện thoại hỗ trợ.");
      return;
    }
    const sanitized = SUPPORT_PHONE.replace(/\s+/g, "");
    window.location.href = `tel:${sanitized}`;
  };

  const tableLabel = formatTableLabel(tableId);

  return (
    <div className="screen">
      <header className="hero">
        <div className="hero__badge">QR Dining</div>
        <h1>Chào mừng quý khách!</h1>
        <p className="hero__subtitle">
          Đường dẫn này giúp đặt món và hỗ trợ trực tiếp tại bàn qua mã QR.
        </p>
      </header>

      <main className="content">
        <section className="card">
          <span className="card__eyebrow">Thông tin bàn</span>
          <h2 className="card__title">{tableLabel}</h2>
          <p className="card__description">
            Nhân viên có thể xác nhận với mã QR của bàn. Hãy bắt đầu đặt món hoặc yêu cầu hỗ trợ.
          </p>

          <div className="action-list">
            <button className="btn btn--primary" type="button" onClick={handleStartOrder}>
              Đặt món ngay
            </button>
            <button className="btn btn--ghost" type="button" onClick={handleCallStaff}>
              Gọi nhân viên
            </button>
            <button className="btn btn--ghost" type="button" onClick={handleCopyLink}>
              Sao chép link bàn
            </button>
          </div>
        </section>

        <section className="card card--subtle">
          <h3>Cập nhật số bàn</h3>
          <p className="card__description">
            Nếu bạn không quét QR hoặc cần đổi chỗ, nhập số bàn vào đây để cập nhật.
          </p>

          <form className="form" onSubmit={handleSubmit}>
            <label className="input-group">
              <span>Số bàn</span>
              <input
                inputMode="numeric"
                placeholder="Nhập số bàn..."
                value={manualInput}
                onChange={(event) => setManualInput(event.target.value)}
              />
            </label>
            <button className="btn btn--primary" type="submit">
              Lưu thay đổi
            </button>
          </form>
        </section>
      </main>

      <footer className="footer">
        <span>© {new Date().getFullYear()} QR Dinning Experience</span>
      </footer>

      {feedback && <FeedbackBanner message={feedback.text} tone={feedback.tone} />}
    </div>
  );
}

export default App;
