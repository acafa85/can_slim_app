import { useState, useEffect } from "react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface InvestorData {
  id: string;
  name: string;
  fund: string;
  cik: string;
  portfolioValue: number;
  filingDate: string;
  quarter: string;
  ytd: string;
  aum: string;
}

export function useInvestors() {
  const [investors, setInvestors] = useState<InvestorData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchInvestors() {
      try {
        const response = await axios.get(`${API_URL}/investors/top`);
        if (response.data.status === "success" || response.data.status === "mock") {
          setInvestors(response.data.data);
        }
      } catch (err) {
        setError("Error al cargar los inversores institucionales.");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchInvestors();
  }, []);

  return { investors, loading, error };
}
