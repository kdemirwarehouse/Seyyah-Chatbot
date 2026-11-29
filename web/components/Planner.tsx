"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, postPlan } from "@/lib/api";
import type { CityKey, PlanPlace, TripPlan } from "@/lib/types";

const CITIES: { key: CityKey; name: string }[] = [
  { key: "istanbul", name: "İstanbul" },
  { key: "antalya", name: "Antalya" },
  { key: "elazig", name: "Elazığ" },
];

function Stop({ icon, label, place }: { icon: string; label?: string; place: PlanPlace }) {
  return (
    <div className="stop">
      <span className="icon" aria-hidden="true">{icon}</span>
      <div>
        <h3>
          {label && <span className="muted">{label}: </span>}
          {place.title}
          <span className="badge-ref" title="Kaynak numarası">[{place.ref}]</span>
        </h3>
        <p>{place.snippet.length > 180 ? `${place.snippet.slice(0, 180).trimEnd()}…` : place.snippet}</p>
        {place.source_url && (
          <a href={place.source_url} target="_blank" rel="noopener noreferrer">Kaynağı aç ↗</a>
        )}
      </div>
    </div>
  );
}

export function Planner() {
  const [city, setCity] = useState<CityKey>("antalya");
  const [days, setDays] = useState(2);
  const [interests, setInterests] = useState("");
  const [plan, setPlan] = useState<TripPlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function generate(next: { city: CityKey; days: number; interests: string }) {
    setBusy(true);
    setError(null);
    try {
      setPlan(await postPlan({ ...next, interests: next.interests.trim() }));
    } catch (err) {
      setPlan(null);
      setError(err instanceof ApiError ? err.message : "Plan oluşturulamadı.");
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void generate({ city, days, interests });
  }

  // /plan?city=antalya&days=2&interests=şelale bağlantısı planı otomatik oluşturur.
  const auto = useRef(false);
  useEffect(() => {
    if (auto.current) return;
    auto.current = true;
    const q = new URLSearchParams(window.location.search);
    const c = q.get("city") as CityKey | null;
    if (!c || !CITIES.some((x) => x.key === c)) return;
    const d = Math.min(5, Math.max(1, Number(q.get("days")) || 2));
    const i = (q.get("interests") ?? "").slice(0, 200);
    setCity(c);
    setDays(d);
    setInterests(i);
    void generate({ city: c, days: d, interests: i });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div>
      <section className="hero">
        <h1>Gezi planı oluştur</h1>
        <p>Şehri, gün sayısını ve ilgi alanlarınızı seçin; her gün için yerler, bir yemek ve hediyelik önerisi hazırlanır.</p>
      </section>

      <form className="planner-form" onSubmit={onSubmit}>
        <fieldset className="field">
          <legend>Şehir</legend>
          <div className="segmented">
            {CITIES.map((c) => (
              <label key={c.key}>
                <input type="radio" name="city" checked={city === c.key} onChange={() => setCity(c.key)} />
                <span>{c.name}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <fieldset className="field">
          <legend>Gün sayısı</legend>
          <div className="segmented">
            {[1, 2, 3, 4, 5].map((d) => (
              <label key={d}>
                <input type="radio" name="days" checked={days === d} onChange={() => setDays(d)} />
                <span>{d}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <label className="field">
          <span>İlgi alanları <span className="muted">(isteğe bağlı)</span></span>
          <input className="text-input" value={interests} maxLength={200}
            placeholder="örn. antik kent, şelale, müze" onChange={(e) => setInterests(e.target.value)} />
        </label>
        <button className="btn" type="submit" disabled={busy}>{busy ? "Hazırlanıyor…" : "Planı oluştur"}</button>
      </form>

      {error && <div className="error" role="alert" style={{ marginTop: 16 }}>{error}</div>}

      {plan && (
        <section className="plan" aria-label={`${plan.city_name} gezi planı`}>
          {plan.days.map((d) => (
            <article key={d.day} className="day">
              <h2>{d.day}. gün</h2>
              {d.places.map((p) => <Stop key={p.entry_id} icon="📍" place={p} />)}
              {d.food && <Stop icon="🍽️" label="Yemek" place={d.food} />}
            </article>
          ))}
          {plan.gift && (
            <article className="day">
              <h2>Hediyelik</h2>
              <Stop icon="🎁" place={plan.gift} />
            </article>
          )}
          <p className="hint">{plan.note}</p>
        </section>
      )}
    </div>
  );
}
