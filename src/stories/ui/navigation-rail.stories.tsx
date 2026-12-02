import * as React from "react";
import { NavigationRail } from "@/components/ui/navigation-rail";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Navigation Rail",
  component: NavigationRail,
  parameters: { layout: "centered" },
} satisfies Meta<typeof NavigationRail>;

export default meta;

type Story = StoryObj<typeof NavigationRail>;

export const Playground: Story = {
  args: {},
  render: (args) => <NavigationRail {...args} />,
};
