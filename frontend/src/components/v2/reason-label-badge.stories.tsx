import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { ReasonLabelBadge } from "@/components/v2/reason-label-badge";

const meta: Meta<typeof ReasonLabelBadge> = {
  title: "V2/ReasonLabelBadge",
  component: ReasonLabelBadge,
  tags: ["autodocs"],
};

export default meta;
type Story = StoryObj<typeof ReasonLabelBadge>;

export const NoBet: Story = {
  args: {
    label: "優位性が低い",
    code: "EV_INSUFFICIENT",
    variant: "no_bet",
    hint: "期待値が閾値を下回ったため見送り",
  },
};

export const Evidence: Story = {
  args: {
    label: "採用根拠あり",
    variant: "evidence",
  },
};

export const Warning: Story = {
  args: {
    label: "警戒",
    variant: "warning",
  },
};
