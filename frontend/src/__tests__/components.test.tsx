import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { RiskHeatmap } from '../components/RiskHeatmap';
import { ComparisonTable } from '../components/ComparisonTable';
import { FindingCard } from '../components/FindingCard';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { StatusBadge } from '../components/StatusBadge';
import { Finding } from '../types';

describe('LegalOps Lease AI Frontend Components', () => {
  it('renders DisclaimerBanner with human review warning', () => {
    render(<DisclaimerBanner />);
    expect(screen.getByText(/HUMAN DECISION REQUIRED/i)).toBeTruthy();
  });

  it('renders StatusBadge for CLEAN without showing APPROVED', () => {
    render(<StatusBadge status="CLEAN" />);
    expect(screen.getByText(/CLEAN \(COMPLIANT\)/i)).toBeTruthy();
    expect(screen.queryByText(/APPROVED/i)).toBeNull();
  });

  it('renders RiskHeatmap with composite score and explainable contributions', () => {
    render(
      <RiskHeatmap
        riskScore={65}
        riskCategory="ELEVATED"
        categoryScores={{ Financial: 40, 'Term & Termination': 25 }}
        riskExplanation={[
          {
            clause_name: 'Security Deposit Amount',
            category: 'Financial',
            finding_type: 'DEVIATION',
            severity: 'HIGH',
            points: 20,
            reason: 'HIGH DEVIATION',
          },
        ]}
      />
    );
    expect(screen.getByText('65')).toBeTruthy();
    expect(screen.getByText(/ELEVATED RISK EXPOSURE/i)).toBeTruthy();
    expect(screen.getByText(/\+20 pts/i)).toBeTruthy();
  });

  it('renders ComparisonTable rows with exact quotes and missing flags', () => {
    render(
      <ComparisonTable
        matrix={[
          {
            policy_name: 'Security Deposit',
            category: 'Financial',
            status: 'DEVIATION',
            severity: 'HIGH',
            company_standard: '1-3 months',
            agreement_position: '5 months',
            exact_quote: 'five (5) months base rent',
            page_number: 2,
            delta_summary: 'Exceeds max',
          },
          {
            policy_name: 'Deposit Return Timeline',
            category: 'Financial',
            status: 'MISSING',
            severity: 'HIGH',
            company_standard: 'Within 30 days',
            agreement_position: 'MISSING FROM AGREEMENT',
            exact_quote: '',
            page_number: null,
            delta_summary: 'Silent',
          },
        ]}
      />
    );
    expect(screen.getByText('Security Deposit')).toBeTruthy();
    expect(screen.getByText(/five \(5\) months base rent/i)).toBeTruthy();
    expect(screen.getByText(/Page 2/i)).toBeTruthy();
    expect(screen.getByText(/Silence treated as finding/i)).toBeTruthy();
  });

  it('renders FindingCard with partial compliance and ambiguity alerts', () => {
    const mockFinding: Finding = {
      id: 'f1',
      review_id: 'r1',
      clause_id: 'c1',
      finding_type: 'DEVIATION',
      category: 'Financial',
      clause_name: 'Security Deposit Amount',
      severity: 'MEDIUM',
      exact_quote: 'non-refundable deposit equal to two (2) months',
      page_number: 1,
      line_number: 5,
      company_standard: '1-3 months refundable',
      agreement_position: '2 months non-refundable',
      plain_explanation: 'Partially compliant deposit amount but non-refundable.',
      recommended_action: 'Remove non-refundable condition.',
      is_evidence_verified: true,
      evidence_match_score: 1.0,
      verification_note: 'Exact verbatim match',
      compliance_level: 'PARTIAL',
      confidence_score: 0.72,
      is_ambiguous: true,
      ambiguous_phrases: [{ phrase: 'reasonable time', reason: 'No concrete day count.' }],
      needs_human_review: true,
      human_action: 'PENDING',
      human_override: false,
      human_override_comment: '',
      created_at: new Date().toISOString(),
    };

    render(
      <MemoryRouter>
        <FindingCard finding={mockFinding} reviewId="r1" />
      </MemoryRouter>
    );
    expect(screen.getByText('PARTIAL COMPLIANCE')).toBeTruthy();
    expect(screen.getByText(/Ambiguous Wording Detected/i)).toBeTruthy();
    expect(screen.getByText(/reasonable time/i)).toBeTruthy();
    expect(screen.getByText(/Confidence 72%/i)).toBeTruthy();
  });
});
