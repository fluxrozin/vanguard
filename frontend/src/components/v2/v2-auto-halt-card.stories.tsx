import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";

const meta: Meta<typeof V2AutoHaltCard> = {
  title: "V2/V2AutoHaltCard",
  component: V2AutoHaltCard,
  tags: ["autodocs"],
};

export default meta;
type Story = StoryObj<typeof V2AutoHaltCard>;

export const Active: Story = {
  args: {
    snapshot: { status: "active", triggered: [] },
  },
};

export const Halt: Story = {
  args: {
    snapshot: {
      status: "halt",
      triggered: ["consecutive_losses_20", "rolling_50_roi_below_0_85"],
    },
  },
};
