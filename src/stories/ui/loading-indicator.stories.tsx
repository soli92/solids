import * as React from "react";
import { LoadingIndicator } from "@/components/ui/loading-indicator";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Loading Indicator",
  component: LoadingIndicator,
  parameters: { layout: "centered" },
} satisfies Meta<typeof LoadingIndicator>;

export default meta;

type Story = StoryObj<typeof LoadingIndicator>;

export const Playground: Story = {
  args: {},
  render: (args) => <LoadingIndicator {...args} />,
};
