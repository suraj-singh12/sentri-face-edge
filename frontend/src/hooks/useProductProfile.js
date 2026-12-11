import { createContext, useContext } from "react";

export const ProductProfileContext = createContext(true);
export const FormDraftContext = createContext(null);
export const useRankCountry = () => useContext(ProductProfileContext);

const historyFields = new Set(["previous_rank", "new_rank", "previous_country", "new_country"]);

export function discardRestrictedCache(value, parent = "") {
  if (Array.isArray(value)) return value.map(item => discardRestrictedCache(item, parent));
  if (!value || typeof value !== "object") return value;
  return Object.fromEntries(Object.entries(value).flatMap(([key, item]) => {
    if (historyFields.has(key) || key === "country" || (key === "rank" &&
        !(Number.isInteger(item) && ["match", "matches", "suggestions"].includes(parent)))) return [];
    return [[key, discardRestrictedCache(item, key)]];
  }));
}
