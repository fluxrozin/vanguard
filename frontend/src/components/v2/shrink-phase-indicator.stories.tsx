import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { ShrinkPhaseIndicator } from "@/components/v2/shrink-phase-indicator";

const meta: Meta<typeof ShrinkPhaseIndicator> = {
  title: "V2/ShrinkPhaseIndicator",
  component: ShrinkPhaseIndicator,
  tags: ["autodocs"],
};

export default meta;
type Story = StoryObj<typeof ShrinkPhaseIndicator>;

export const Normal: Story = {
  args: {
    input: { recommendedAction: "continue" },
  },
};

export const Shrink: Story = {
  args: {
    input: { recommendedAction: "reduce" },
  },
};

export const Halt: Story = {
  args: {
    input: { guardrailTriggered: true },
  },
};
