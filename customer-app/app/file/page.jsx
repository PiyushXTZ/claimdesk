"use client";

import { useState } from "react";
import { useAuth } from "@/lib/api";
import StepVerify from "@/components/wizard/StepVerify";
import StepIncident from "@/components/wizard/StepIncident";
import StepGarage from "@/components/wizard/StepGarage";
import StepDocuments from "@/components/wizard/StepDocuments";
import StepEstimate from "@/components/wizard/StepEstimate";
import StepReview from "@/components/wizard/StepReview";

const STEPS = ["Policy", "Incident", "Garage", "Documents", "Estimate", "Review"];

export default function FileClaim() {
  useAuth();
  const [step, setStep] = useState(0);
  const [data, setData] = useState({
    policy: null,          // validated policy object from /api/validate/policy
    claim_type: "",
    incident_date: "",
    description: "",
    garage: null,          // selected garage object
    payment_method: "cashless",
    documents_submitted: [],
    estimate: [],          // [{ item, part_type, amount_inr }]
    garage_later: false,
  });

  const set = (patch) => setData((d) => ({ ...d, ...patch }));

  return (
    <div className="pb-10">
      <div className="mb-6">
        <h1 className="text-xl font-bold">File a claim</h1>
        <p className="text-sm text-slate-600">Six short steps. You can stop any time — nothing is lost.</p>
        <div className="mt-4 flex items-center gap-1.5">
          {STEPS.map((label, i) => (
            <div key={label} className="flex-1">
              <div className={`h-1.5 rounded-full ${i <= step ? "bg-indigo-600" : "bg-slate-200"}`} />
              <div className={`mt-1 text-[10px] font-medium ${i === step ? "text-indigo-600" : "text-slate-400"}`}>
                {label}
              </div>
            </div>
          ))}
        </div>
      </div>

      {step === 0 && <StepVerify data={data} set={set} next={() => setStep(1)} />}
      {step === 1 && <StepIncident data={data} set={set} next={() => setStep(2)} back={() => setStep(0)} />}
      {step === 2 && <StepGarage data={data} set={set} next={() => setStep(3)} back={() => setStep(1)} />}
      {step === 3 && <StepDocuments data={data} set={set} next={() => setStep(4)} back={() => setStep(2)} />}
      {step === 4 && <StepEstimate data={data} set={set} next={() => setStep(5)} back={() => setStep(3)} />}
      {step === 5 && <StepReview data={data} set={set} back={() => setStep(4)} />}
    </div>
  );
}
