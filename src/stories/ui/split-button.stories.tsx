import * as React from "react";
import { SplitButton } from "@/components/ui/split-button";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Split Button",
  component: SplitButton,
  parameters: { layout: "centered" },
} satisfies Meta<typeof SplitButton>;

export default meta;

type Story = StoryObj<typeof SplitButton>;

export const Playground: Story = {
  args: {},
  render: (args) => <SplitButton {...args} />,
};
